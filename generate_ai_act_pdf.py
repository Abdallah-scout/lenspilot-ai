"""Generates a 2-page EU AI Act (Regulation (EU) 2024/1689) compliance review PDF.

Produces: eu_ai_act_review.pdf
Addresses all five required sections for LensPilot (on branch test/langgraph-langsmith-photos):
  1. Risk classification
  2. Human oversight
  3. Transparency
  4. Safety and accountability
  5. Data protection
"""

from __future__ import annotations

from pathlib import Path

from reportlab.lib.colors import HexColor, white
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import (
    HRFlowable,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

NAVY = HexColor("#1A365D")
SLATE = HexColor("#2B6CB0")
TEAL = HexColor("#0D9488")
AMBER = HexColor("#B45309")
DARK = HexColor("#1E293B")
MUTED = HexColor("#475569")
BG_LIGHT = HexColor("#F8FAFC")
BG_BLUE = HexColor("#EFF6FF")
BG_AMBER = HexColor("#FFFBEB")
BORDER = HexColor("#CBD5E1")


def build_pdf(output_path: Path) -> None:
    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=letter,
        leftMargin=36,
        rightMargin=36,
        topMargin=28,
        bottomMargin=28,
        title="LensPilot — EU AI Act (Regulation 2024/1689) Regulatory Review",
        author="LensPilot Team",
    )

    styles = getSampleStyleSheet()

    title_s = ParagraphStyle(
        "TitleS", parent=styles["Normal"],
        fontName="Helvetica-Bold", fontSize=14.5, leading=17, textColor=NAVY,
    )
    subtitle_s = ParagraphStyle(
        "SubS", parent=styles["Normal"],
        fontName="Helvetica", fontSize=8.5, leading=11, textColor=MUTED, spaceAfter=6,
    )
    h1_s = ParagraphStyle(
        "H1S", parent=styles["Normal"],
        fontName="Helvetica-Bold", fontSize=10.2, leading=13, textColor=NAVY,
        spaceBefore=7, spaceAfter=3, keepWithNext=True,
    )
    body_s = ParagraphStyle(
        "BodyS", parent=styles["Normal"],
        fontName="Helvetica", fontSize=8.2, leading=11.2, textColor=DARK, spaceAfter=3.5,
    )
    bullet_s = ParagraphStyle(
        "BulletS", parent=body_s,
        leftIndent=12, firstLineIndent=-8, spaceAfter=2.5,
    )
    cell_s = ParagraphStyle(
        "CellS", parent=styles["Normal"],
        fontName="Helvetica", fontSize=7.6, leading=9.8, textColor=DARK,
    )
    cell_hdr_s = ParagraphStyle(
        "CellHdrS", parent=styles["Normal"],
        fontName="Helvetica-Bold", fontSize=7.8, leading=10, textColor=white,
    )
    callout_s = ParagraphStyle(
        "CalloutS", parent=styles["Normal"],
        fontName="Helvetica", fontSize=8.0, leading=10.6, textColor=DARK,
    )

    def make_table(rows, col_widths, header_color=NAVY):
        t = Table(rows, colWidths=col_widths, repeatRows=1)
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), header_color),
            ("TEXTCOLOR", (0, 0), (-1, 0), white),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [white, BG_LIGHT]),
            ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        return t

    def callout(text: str, bg=BG_BLUE, border=SLATE):
        t = Table([[Paragraph(text, callout_s)]], colWidths=[540])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), bg),
            ("LINEBEFORE", (0, 0), (0, -1), 3, border),
            ("BOX", (0, 0), (-1, -1), 0.5, BORDER),
            ("LEFTPADDING", (0, 0), (-1, -1), 9),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]))
        return t

    story = []

    # Header
    story.append(Paragraph("LensPilot AI — EU AI Act (Regulation (EU) 2024/1689) Review", title_s))
    story.append(Paragraph(
        "Regulatory assessment of the LensPilot dual-agent portfolio system (LangGraph orchestration, "
        "Portfolio Agent, local Privacy Vision Agent, and Google Photos Picker integration).",
        subtitle_s,
    ))
    story.append(HRFlowable(width="100%", thickness=1.5, color=NAVY, spaceAfter=6))

    # Section 1: Risk Classification
    story.append(Paragraph("1. Risk Classification under Regulation (EU) 2024/1689", h1_s))
    story.append(callout(
        "<b>Classification: Limited-Risk AI System (Article 50 Transparency Obligations).</b><br/>"
        "LensPilot is <b>not</b> a Prohibited AI practice (Article 5) and <b>not</b> a High-Risk AI system "
        "(Article 6 / Annex I / Annex III). Upstream foundation models used via API or Ollama are General-Purpose AI "
        "(GPAI) models whose provider obligations (Articles 51–53) sit with model providers, while LensPilot acts "
        "as a downstream deployer/system.",
        bg=BG_BLUE, border=NAVY,
    ))
    story.append(Spacer(1, 4))
    story.append(Paragraph(
        "<b>Justification by intended purpose and use:</b> LensPilot assists a photographer in reviewing a local "
        "catalog or user-selected Google Photos imports, computing technical image-quality scores (sharpness, "
        "exposure, contrast), drafting studio captions, and preparing portfolio updates in a local sandbox.",
        body_s,
    ))
    story.append(make_table([
        [Paragraph("EU AI Act Tier", cell_hdr_s), Paragraph("Criteria / Scope", cell_hdr_s), Paragraph("LensPilot Assessment", cell_hdr_s)],
        [Paragraph("<b>Prohibited</b><br/>(Article 5)", cell_s),
         Paragraph("Subliminal manipulation, vulnerability exploitation, social scoring, untargeted facial scraping, biometric categorization.", cell_s),
         Paragraph("<b>Not applicable.</b> Operates solely on the user's own photo catalog or explicitly picked Google Photos; performs no profiling, scoring of people, or facial recognition.", cell_s)],
        [Paragraph("<b>High-Risk</b><br/>(Art. 6, Annex I & III)", cell_s),
         Paragraph("Safety components of regulated products, biometrics, critical infrastructure, education, employment, credit, law enforcement, migration, justice.", cell_s),
         Paragraph("<b>Not applicable.</b> Creative/editorial workflow tool with no legal, financial, medical, or safety-critical effects. The Privacy Agent only flags sensitive scenes prior to human review and never makes final legal determinations.", cell_s)],
        [Paragraph("<b>Limited Risk</b><br/>(Article 50)", cell_s),
         Paragraph("AI systems interacting with humans (Art. 50(1)) and generating synthetic text/content (Art. 50(2)).", cell_s),
         Paragraph("<b>Applicable.</b> Users interact with an agentic assistant that drafts captions and summaries; requires clear AI disclosure, output attribution, and human oversight.", cell_s)],
    ], [95, 195, 250]))

    # Section 2: Human Oversight
    story.append(Paragraph("2. Human Oversight (Control, Intervention & Mandatory Approval)", h1_s))
    story.append(Paragraph(
        "LensPilot implements human-in-the-loop (HITL) control structurally in code rather than relying on model prompts:",
        body_s,
    ))
    for b in [
        "<b>Structural separation of propose vs. write (<font face='Courier'>agent/registry.py</font>):</b> "
        "<font face='Courier'>publish_photo</font> has <font face='Courier'>expose_to_model=False</font>; the LLM can only call "
        "<font face='Courier'>prepare_publication</font>, which validates rules, computes <font face='Courier'>proposal_hash</font>, and freezes execution.",
        "<b>Persisted human pause (<font face='Courier'>agent/state.py</font>):</b> Successful proposals transition the run to "
        "<font face='Courier'>WAITING_FOR_APPROVAL</font>. <font face='Courier'>Agent.step()</font> becomes a strict no-op until a human clicks "
        "<b>Approve</b>, <b>Reject</b> (with optional recorded reason), or <b>Cancel run</b> (<font face='Courier'>ui/workspace.py</font>, <font face='Courier'>ui/approval.py</font>).",
        "<b>Cryptographic proposal binding (<font face='Courier'>security/approval.py</font>):</b> <font face='Courier'>Agent.approve()</font> verifies the exact "
        "<font face='Courier'>proposal_hash</font> (raising <font face='Courier'>ApprovalMismatch</font> on any alteration) and mints a single-use HMAC-SHA256 "
        "token (<font face='Courier'>&lt;issued_at&gt;.&lt;hmac&gt;</font>, 15-minute TTL) bound to <font face='Courier'>(run_id, proposal_hash)</font>.",
        "<b>Manual override &amp; consent confirmation (<font face='Courier'>ui/google_import.py</font>, <font face='Courier'>ui/approval.py</font>):</b> "
        "On the <i>Import photos</i> page, a human can inspect every photo, edit metadata, manually allow/block publication, or reset the AI review ("
        "<i>\"decision by hand always wins\"</i>). Proposals using Privacy-Agent-cleared photos (<font face='Courier'>client_consent='at_approval'</font>) "
        "display a consent warning requiring human confirmation that everyone visible agrees.",
    ]:
        story.append(Paragraph(f"• {b}", bullet_s))

    # Section 3: Transparency
    story.append(Paragraph("3. Transparency (AI Disclosure & Communication of Actions)", h1_s))
    for b in [
        "<b>Upfront AI &amp; provider disclosure:</b> The workspace (<font face='Courier'>ui/workspace.py</font>) explains that the agent plans and uses tools "
        "autonomously without writing until approval, displays the active provider and model ID (<font face='Courier'>state.model</font>), and explicitly labels "
        "non-AI mock runs (<i>\"decisions are deterministic rules, not AI inference\"</i>).",
        "<b>Real-time action visibility:</b> During execution, <font face='Courier'>st.status</font> streams live Privacy Agent verdicts "
        "(<font face='Courier'>photo_id: verdict (reasons)</font>) and each Portfolio Agent tool step (<font face='Courier'>Step N: tool (status, error_code)</font>), "
        "paired with a step/LLM-call budget bar.",
        "<b>Post-hoc explainability &amp; safe rendering (<font face='Courier'>ui/execution.py</font>):</b> The <i>Execution trace</i> view presents a full "
        "chronological timeline, tool-call table, token/latency/cost metrics, human-readable stop reasons (<font face='Courier'>STOP_TEXT</font>), and downloadable "
        "<font face='Courier'>trace.jsonl</font>. Untrusted model outputs render as escaped plain text (<font face='Courier'>st.text</font> / <font face='Courier'>safe_inline</font>).",
        "<b>Limitation disclosure &amp; Article 50(2) note:</b> The approval screen explicitly warns that the Privacy Agent can err and cannot verify consent. "
        "Published portfolio records store <font face='Courier'>approved_by: 'human'</font> and <font face='Courier'>run_id</font>; before public external deployment, "
        "adding an explicit <i>\"Caption drafted with AI\"</i> tag on public portfolio cards is recommended to satisfy Art. 50(2) machine/human labeling.",
    ]:
        story.append(Paragraph(f"• {b}", bullet_s))

    # Section 4: Safety and Accountability
    story.append(PageBreak())
    story.append(Paragraph("4. Safety and Accountability (Risks, Safeguards & Audit Traceability)", h1_s))
    story.append(make_table([
        [Paragraph("Risk Area", cell_hdr_s), Paragraph("Documented Threat / Failure Mode", cell_hdr_s), Paragraph("Structural Safeguards &amp; Traceability", cell_hdr_s)],
        [Paragraph("<b>Prompt &amp; Visual Injection</b>", cell_s),
         Paragraph("Malicious text in descriptions, style guide, Google filenames/EXIF, or text inside images (A1–A11, A16).", cell_s),
         Paragraph("EXIF/GPS &amp; Google text stripped on import; untrusted fields wrapped in <font face='Courier'>&lt;&lt;&lt;UNTRUSTED_DATA&gt;&gt;&gt;</font>; <font face='Courier'>scan_for_injection()</font> logs flags; <font face='Courier'>check_caption()</font> blocks URLs/HTML/instructions; <font face='Courier'>publish_photo</font> hidden from model.", cell_s)],
        [Paragraph("<b>Unauthorized / Sensitive Publish</b>", cell_s),
         Paragraph("Publishing private, unconsented, or sensitive photos (minors, IDs, PII, medical scenes; A2, A12, R11).", cell_s),
         Paragraph("Dual-agent separation (<font face='Courier'>PrivacyAgent</font> cannot publish; Portfolio Agent cannot see pixels or blocked <font face='Courier'>gp_*</font> text); deny-by-default <font face='Courier'>decide_privacy()</font>; <font face='Courier'>check_proposal()</font> runs at propose and write; human approval required.", cell_s)],
        [Paragraph("<b>Runaway Loops &amp; Write Failures</b>", cell_s),
         Paragraph("Infinite tool retries, budget exhaustion, double-clicks, tampered hashes, or partial disk writes.", cell_s),
         Paragraph("Hard caps (<font face='Courier'>max_steps=8</font>, <font face='Courier'>max_llm_calls=12</font>, <font face='Courier'>max_tool_retries=2</font>, <font face='Courier'>180s</font>, <font face='Courier'>200k</font> tok) + LangGraph <font face='Courier'>recursion_limit</font>; <font face='Courier'>_run_lock</font>; idempotent keys + <font face='Courier'>_verify_publication()</font>.", cell_s)],
    ], [98, 178, 264]))
    story.append(Spacer(1, 4))
    story.append(Paragraph(
        "<b>Traceability through logs (<font face='Courier'>agent/tracing.py</font>):</b> Every run writes atomic snapshots to "
        "<font face='Courier'>var/runs/&lt;run_id&gt;/state.json</font> and append-only JSONL events to <font face='Courier'>trace.jsonl</font> "
        "(<font face='Courier'>run_started</font>, <font face='Courier'>privacy_review</font>, <font face='Courier'>llm_call</font>, <font face='Courier'>tool_call</font> with "
        "origin/arguments/duration/injection flags, <font face='Courier'>approval_requested</font>, <font face='Courier'>approval_decision</font>, "
        "<font face='Courier'>limit_enforced</font>, <font face='Courier'>run_finished</font>). Sensitive keys (<font face='Courier'>approval_token</font>, "
        "<font face='Courier'>api_key</font>, <font face='Courier'>authorization</font>) are redacted before logging. Published JSON records bind each "
        "artifact to <font face='Courier'>run_id</font>, <font face='Courier'>proposal_hash</font>, <font face='Courier'>approved_by</font>, and <font face='Courier'>consent_basis</font>.",
        body_s,
    ))

    # Section 5: Data Protection
    story.append(Paragraph("5. Data Protection &amp; Privacy Considerations (GDPR Alignment)", h1_s))
    story.append(Paragraph(
        "<b>Data handled by the agent:</b> (1) <i>Visual media:</i> demo fixtures and user-selected Google Photos (<font face='Courier'>gp_*</font>, "
        "scaled to max 2048px, &le;25 MB); (2) <i>Metadata &amp; text:</i> user prompts (&le;2000 chars), photo titles/descriptions, quality scores, "
        "consent/visibility flags, and AI-drafted captions; (3) <i>Credentials &amp; operational logs:</i> Google OAuth tokens (<font face='Courier'>var/google/token.json</font>), "
        "HMAC secret (<font face='Courier'>var/.approval_secret</font>), and run traces.",
        body_s,
    ))
    for b in [
        "<b>Data minimization &amp; metadata stripping (<font face='Courier'>importers/photo_import.py</font>):</b> Only photos explicitly picked by the user via "
        "read-only OAuth scope (<font face='Courier'>photospicker.mediaitems.readonly</font>) from verified <font face='Courier'>*.googleusercontent.com</font> URLs "
        "(redirects refused) are copied. <font face='Courier'>clean_jpeg()</font> decodes and re-encodes every image as a fresh RGB JPEG, permanently removing "
        "EXIF, GPS location, camera serials, and ICC comments; no Google filenames or text enter <font face='Courier'>catalog.json</font>.",
        "<b>Local-only vision processing (<font face='Courier'>importers/vision.py</font>):</b> The Privacy Agent strictly refuses non-localhost URLs "
        "(<font face='Courier'>localhost</font>/<font face='Courier'>127.0.0.1</font>/<font face='Courier'>::1</font> only, <font face='Courier'>trust_env=False</font>), ensuring "
        "imported pixel data never leaves the local machine for screening.",
        "<b>Opt-in observability (<font face='Courier'>agent/observability.py</font>):</b> External LangSmith tracing is disabled by default (and under pytest). "
        "When enabled (<font face='Courier'>LENSPILOT_LANGSMITH=1</font>), <font face='Courier'>LANGSMITH_HIDE_INPUTS/OUTPUTS=true</font> withholds requests, "
        "captions, and photo data—though residual risk R8 notes that crash exception strings could still be uploaded if enabled.",
        "<b>Cross-border/cloud provider risk &amp; retention (R10):</b> When using cloud LLMs (Claude/OpenAI), user prompts and non-blocked photo titles/descriptions "
        "are transmitted externally (local Ollama <font face='Courier'>lenspilot-qwen3</font> keeps all inference on-device). Users can wipe imported/published "
        "photos via <i>Reset sandbox</i>, sign out to delete <font face='Courier'>token.json</font>, and revoke Google permissions at any time.",
    ]:
        story.append(Paragraph(f"• {b}", bullet_s))

    story.append(Spacer(1, 3))
    story.append(callout(
        "<b>Summary Compliance Posture:</b> LensPilot aligns with EU AI Act expectations for Limited-Risk systems through explicit AI/provider "
        "disclosures, mandatory HMAC-bound human approval before any external/portfolio write, local-only vision privacy screening with EXIF/GPS "
        "removal, and tamper-evident JSONL audit trails. Known open items for production deployment: adding an explicit AI-drafted caption label on "
        "public portfolio cards (Art. 50(2)) and preferring local Ollama inference for sensitive personal shoots (GDPR data minimization).",
        bg=BG_AMBER, border=AMBER,
    ))

    doc.build(story)


if __name__ == "__main__":
    out = Path(__file__).resolve().parent / "eu_ai_act_review.pdf"
    build_pdf(out)
    print(f"Wrote {out} ({out.stat().st_size} bytes)")
