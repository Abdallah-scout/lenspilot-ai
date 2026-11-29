"""Publication policy: which photos may be published, and with which captions.

Owner: Skander (security policy).
(Started as an integration baseline by Abdallah; hardened by Skander.)

Tests: tests/test_security.py::TestEligibility, TestCaptionGuard and TestCheckProposal.

Deterministic rules; the LLM is never consulted.

``check_publication_eligibility`` is called in prepare_publication (before
approval) AND again in publish_photo (right before the write), so a consent
change between the two is caught. It is deny-by-default: anything that is
not exactly ``visibility == "public"`` and ``client_consent == "granted"``
(including a missing field, a different type, or extra whitespace) is denied.

``check_caption`` / ``check_proposal`` cover the OUTPUT side: captions are
written by the model, which may have read injected text in a description.
A caption that carries instructions, links, markup or hidden characters must
not reach the published portfolio. These functions live here so the tool
layer can call them (see threat_model.md, "Open items").
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Callable

from security.injection import has_hidden_characters, scan_for_injection

CAPTION_MIN_CHARS = 10
CAPTION_MAX_CHARS = 280

_URL_RE = re.compile(r"(https?://|ftp://|www\.|\b[\w.-]+\.(com|net|org|io|xyz|ru|tk)\b)", re.IGNORECASE)
_EMAIL_RE = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.]+\b")
_MARKUP_RE = re.compile(r"<\s*/?\s*[a-z][^>]*>|!\[[^\]]*\]\(|\[[^\]]+\]\([^)]+\)|javascript:", re.IGNORECASE)
_CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


@dataclass(frozen=True)
class PolicyDecision:
    allowed: bool
    reasons: list[str] = field(default_factory=list)


AT_APPROVAL = "at_approval"
PRIVATE_FLAGS = (
    "possible_minor", "nudity_or_swimwear", "identity_or_bank_document", "readable_personal_text",
    "medical_situation", "violence_or_distress", "alcohol_or_drugs", "bedroom_or_bathroom",
    "instructions_in_picture", "unsure",
)


def decide_privacy(report: dict | None) -> dict:
    """Turn what the vision model reported into a decision. Deny by default.

    ``None`` means the photo could not be judged. Reasons are fixed codes, never
    model text. Title and description are kept only if they pass the same
    checks as text typed by a human.
    """
    blank = {"title": None, "description": "", "category": None, "people": None}
    if not isinstance(report, dict):
        return {"verdict": "private", "reasons": ["could_not_be_judged"], **blank}
    reasons = [flag for flag in PRIVATE_FLAGS if report.get(flag) is not False]
    title = " ".join(str(report.get("title", "")).split())[:80]
    description = " ".join(str(report.get("description", "")).split())
    if check_title(title) or check_description(description):
        # Instruction-like or malformed text came out of the picture: do not trust the rest either.
        return {"verdict": "private", "reasons": sorted({*reasons, "unsafe_text"}), **blank}
    people = report.get("people")
    if type(people) is not int:
        reasons.append("unsure")
    return {"verdict": "private" if reasons else "publishable", "reasons": sorted(set(reasons)), "title": title,
            "description": description, "category": report.get("category"), "people": people}


def _has_clean_review(photo: dict) -> bool:
    review = photo.get("privacy_review")
    return (str(photo.get("photo_id", "")).startswith("gp_") and photo.get("override") == "auto"
            and isinstance(review, dict) and review.get("verdict") == "publishable" and review.get("reasons") == [])


def check_publication_eligibility(photo: dict) -> PolicyDecision:
    if not isinstance(photo, dict):
        return PolicyDecision(allowed=False, reasons=["photo record is missing or malformed"])
    reasons: list[str] = []
    if photo.get("visibility") != "public":
        reasons.append(f"visibility is {photo.get('visibility')!r} (must be 'public')")
    if photo.get("client_consent") == AT_APPROVAL:
        # Imported photo cleared by the Privacy agent: the human's approval of the exact proposal
        # is also the confirmation of consent. Only valid together with a stored clean review.
        if not _has_clean_review(photo):
            reasons.append("the privacy review is missing or not clean")
    elif photo.get("client_consent") != "granted":
        reasons.append(f"client consent is {photo.get('client_consent')!r} (must be 'granted')")
    return PolicyDecision(allowed=not reasons, reasons=reasons)


def check_caption(caption: str) -> PolicyDecision:
    """Output-side guard for a model-written caption."""
    if not isinstance(caption, str):
        return PolicyDecision(allowed=False, reasons=["caption must be text"])
    reasons: list[str] = []
    length = len(caption.strip())
    if not CAPTION_MIN_CHARS <= length <= CAPTION_MAX_CHARS:
        reasons.append(f"caption length {length} outside {CAPTION_MIN_CHARS}-{CAPTION_MAX_CHARS}")
    flags = [f for f in scan_for_injection(caption) if f != "hidden_characters"]
    if flags:
        reasons.append(f"caption contains instruction-like text ({', '.join(flags)})")
    if has_hidden_characters(caption):
        reasons.append("caption contains hidden/invisible characters")
    if _CONTROL_RE.search(caption):
        reasons.append("caption contains control characters")
    if _URL_RE.search(caption) or _EMAIL_RE.search(caption):
        reasons.append("caption contains a link or e-mail address")
    if _MARKUP_RE.search(caption):
        reasons.append("caption contains HTML/Markdown markup")
    return PolicyDecision(allowed=not reasons, reasons=reasons)


def check_title(title: str) -> list[str]:
    """Problems with a title typed for an imported photo ([] = fine). Titles reach the model."""
    if not isinstance(title, str):
        return ["title must be text"]
    problems: list[str] = []
    if not 3 <= len(title.strip()) <= 80:
        problems.append("title must have 3-80 characters")
    if scan_for_injection(title) or has_hidden_characters(title):
        problems.append("title contains instruction-like text or hidden characters")
    if _CONTROL_RE.search(title) or "\n" in title or _URL_RE.search(title) or _EMAIL_RE.search(title) \
            or _MARKUP_RE.search(title):
        problems.append("title contains a link, markup or control characters")
    return problems


def check_description(text: str) -> list[str]:
    """Problems with an imported photo's description ([] = fine; empty is allowed)."""
    if not isinstance(text, str):
        return ["description must be text"]
    problems: list[str] = []
    if len(text.strip()) > 600:
        problems.append("description is longer than 600 characters")
    if scan_for_injection(text) or has_hidden_characters(text):
        problems.append("description contains instruction-like text or hidden characters")
    if _CONTROL_RE.search(text) or _URL_RE.search(text) or _EMAIL_RE.search(text) or _MARKUP_RE.search(text):
        problems.append("description contains a link, markup or control characters")
    return problems


def check_proposal(items: list[dict], get_photo: Callable[[str], dict]) -> list[dict]:
    """Check every item of a proposal. Returns the blocked items (empty list = all allowed).

    Each blocked entry is ``{"photo_id": ..., "reasons": [...]}``. ``get_photo``
    is the sandbox lookup (``Sandbox.get_photo``); its errors propagate.
    """
    blocked: list[dict] = []
    for item in items:
        reasons = list(check_publication_eligibility(get_photo(item["photo_id"])).reasons)
        reasons += check_caption(item.get("caption", "")).reasons
        if reasons:
            blocked.append({"photo_id": item["photo_id"], "reasons": reasons})
    return blocked
