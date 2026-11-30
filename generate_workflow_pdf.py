"""Generates a 2-page landscape PDF diagram of the full LensPilot agent workflow.

Produces: agent_workflow.pdf
Covers the complete flow on branch `test/langgraph-langsmith-photos` from user prompt
through PrivacyAgent pre-review, LangGraph RUN_GRAPH / TURN_GRAPH execution, tool
dispatch and security guards, human approval, orchestrator publishing, and final result.
"""

from __future__ import annotations

from pathlib import Path

from reportlab.lib.colors import HexColor, white
from reportlab.lib.pagesizes import landscape, letter
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen import canvas

PAGE_W, PAGE_H = landscape(letter)  # 792 x 612 pt

# Palette
NAVY = HexColor("#1A365D")
SLATE = HexColor("#2B6CB0")
TEAL = HexColor("#0D9488")
AMBER = HexColor("#D97706")
CRIMSON = HexColor("#DC2626")
EMERALD = HexColor("#059669")
PURPLE = HexColor("#6D28D9")
CHARCOAL = HexColor("#1E293B")
MUTED = HexColor("#475569")
LIGHT_GRAY = HexColor("#94A3B8")
BORDER = HexColor("#CBD5E1")

FILL_CODE = HexColor("#EFF6FF")     # Light blue - orchestrator / code control
FILL_MODEL = HexColor("#F5F3FF")    # Light purple - LLM / vision model
FILL_HUMAN = HexColor("#FFFBEB")    # Light amber - human checkpoint / input
FILL_OK = HexColor("#ECFDF5")       # Light green - success / completed
FILL_ERR = HexColor("#FEF2F2")      # Light red - failure / stopped / cancelled
FILL_SEC = HexColor("#F0FDFA")      # Light teal - security / sandbox
FILL_BG = HexColor("#F8FAFC")       # Panel background


def _draw_round_box(
    c: canvas.Canvas,
    x: float,
    y: float,
    w: float,
    h: float,
    fill: HexColor,
    stroke: HexColor,
    radius: float = 6,
    line_width: float = 1.2,
    dashed: bool = False,
) -> None:
    c.saveState()
    c.setFillColor(fill)
    c.setStrokeColor(stroke)
    c.setLineWidth(line_width)
    if dashed:
        c.setDash(4, 3)
    c.roundRect(x, y, w, h, radius, stroke=1, fill=1)
    c.restoreState()


def _draw_header_box(
    c: canvas.Canvas,
    x: float,
    y: float,
    w: float,
    h: float,
    title: str,
    lines: list[str],
    fill: HexColor,
    accent: HexColor,
    badge: str | None = None,
) -> None:
    """Draw a node box with a colored top header bar and wrapped/bullet lines."""
    _draw_round_box(c, x, y, w, h, fill=fill, stroke=accent, radius=5, line_width=1.2)
    hdr_h = 16
    c.saveState()
    c.setFillColor(accent)
    # Top header strip rounded on top corners
    p = c.beginPath()
    r = 5
    p.moveTo(x, y + h - hdr_h)
    p.lineTo(x + w, y + h - hdr_h)
    p.lineTo(x + w, y + h - r)
    p.arcTo(x + w - 2 * r, y + h - 2 * r, x + w, y + h, startAng=0, extent=90)
    p.lineTo(x + r, y + h)
    p.arcTo(x, y + h - 2 * r, x + 2 * r, y + h, startAng=90, extent=90)
    p.close()
    c.drawPath(p, stroke=0, fill=1)

    c.setFillColor(white)
    c.setFont("Helvetica-Bold", 7.6)
    c.drawString(x + 6, y + h - 11.5, title)

    if badge:
        bw = stringWidth(badge, "Helvetica-Bold", 6.2) + 8
        bx = x + w - bw - 4
        by = y + h - 13.2
        c.setFillColor(HexColor("#FFFFFF"))
        c.roundRect(bx, by, bw, 10, 3, stroke=0, fill=1)
        c.setFillColor(accent)
        c.setFont("Helvetica-Bold", 6.2)
        c.drawCentredString(bx + bw / 2, by + 2.5, badge)

    c.setFillColor(CHARCOAL)
    ty = y + h - hdr_h - 10
    for line in lines:
        if ty < y + 4:
            break
        cx = x + 6
        parts = line.split("**")
        for idx, part in enumerate(parts):
            if not part:
                continue
            font_name = "Helvetica-Bold" if idx % 2 == 1 else "Helvetica"
            c.setFont(font_name, 6.45)
            c.drawString(cx, ty, part)
            cx += stringWidth(part, font_name, 6.45)
        ty -= 9.5
    c.restoreState()


def _draw_pill(
    c: canvas.Canvas,
    x: float,
    y: float,
    w: float,
    h: float,
    label: str,
    sublabel: str | None,
    fill: HexColor,
    stroke: HexColor,
    text_color: HexColor | None = None,
    font_size: float = 7.0,
) -> None:
    _draw_round_box(c, x, y, w, h, fill=fill, stroke=stroke, radius=min(h / 2, 10), line_width=1.3)
    c.saveState()
    c.setFillColor(text_color or stroke)
    c.setFont("Helvetica-Bold", font_size)
    if sublabel:
        c.drawCentredString(x + w / 2, y + h / 2 + 1.5, label)
        c.setFillColor(MUTED)
        c.setFont("Helvetica", 5.9)
        c.drawCentredString(x + w / 2, y + h / 2 - 7.5, sublabel)
    else:
        c.drawCentredString(x + w / 2, y + h / 2 - 2.3, label)
    c.restoreState()


def _arrow_head(c: canvas.Canvas, x: float, y: float, dx: float, dy: float, color: HexColor, size: float = 5.0) -> None:
    """Draw a filled triangle arrowhead at (x, y) pointing in direction (dx, dy)."""
    import math
    length = math.hypot(dx, dy)
    if length == 0:
        return
    ux, uy = dx / length, dy / length
    px, py = -uy, ux
    bx, by = x - ux * size * 1.4, y - uy * size * 1.4
    p = c.beginPath()
    p.moveTo(x, y)
    p.lineTo(bx + px * size * 0.65, by + py * size * 0.65)
    p.lineTo(bx - px * size * 0.65, by - py * size * 0.65)
    p.close()
    c.saveState()
    c.setFillColor(color)
    c.drawPath(p, stroke=0, fill=1)
    c.restoreState()


def _draw_polyline_arrow(
    c: canvas.Canvas,
    pts: list[tuple[float, float]],
    color: HexColor = CHARCOAL,
    width: float = 1.2,
    dashed: bool = False,
    label: str | None = None,
    label_pos: tuple[float, float] | None = None,
    label_bg: HexColor = white,
) -> None:
    c.saveState()
    c.setStrokeColor(color)
    c.setLineWidth(width)
    if dashed:
        c.setDash(3, 2.5)
    p = c.beginPath()
    p.moveTo(pts[0][0], pts[0][1])
    for x, y in pts[1:]:
        p.lineTo(x, y)
    c.drawPath(p, stroke=1, fill=0)
    c.restoreState()
    x1, y1 = pts[-2]
    x2, y2 = pts[-1]
    _arrow_head(c, x2, y2, x2 - x1, y2 - y1, color)
    if label and label_pos:
        _draw_label_tag(c, label_pos[0], label_pos[1], label, color=color, bg=label_bg)


def _draw_label_tag(
    c: canvas.Canvas,
    cx: float,
    cy: float,
    text: str,
    color: HexColor = CHARCOAL,
    bg: HexColor = white,
) -> None:
    c.saveState()
    w = stringWidth(text, "Helvetica-Bold", 6.0) + 6
    h = 9.5
    c.setFillColor(bg)
    c.roundRect(cx - w / 2, cy - h / 2, w, h, 2.5, stroke=0, fill=1)
    c.setFillColor(color)
    c.setFont("Helvetica-Bold", 6.0)
    c.drawCentredString(cx, cy - 2.2, text)
    c.restoreState()


def _draw_page_chrome(c: canvas.Canvas, page_num: int, title: str, subtitle: str) -> None:
    c.saveState()
    # Top accent line
    c.setFillColor(NAVY)
    c.rect(24, PAGE_H - 22, PAGE_W - 48, 2.5, stroke=0, fill=1)
    c.setFont("Helvetica-Bold", 13)
    c.setFillColor(NAVY)
    c.drawString(24, PAGE_H - 38, title)
    c.setFont("Helvetica", 7.8)
    c.setFillColor(MUTED)
    c.drawString(24, PAGE_H - 50, subtitle)
    c.setFont("Helvetica-Bold", 7.5)
    c.setFillColor(SLATE)
    c.drawRightString(PAGE_W - 24, PAGE_H - 38, f"LensPilot Architecture  |  Page {page_num} of 2")
    c.setFont("Helvetica", 7.0)
    c.setFillColor(LIGHT_GRAY)
    c.drawRightString(PAGE_W - 24, PAGE_H - 50, "Branch: test/langgraph-langsmith-photos")
    c.restoreState()


# ---------------------------------------------------------------------------
# PAGE 1: Full End-to-End Agent Workflow
# ---------------------------------------------------------------------------
def draw_page_1(c: canvas.Canvas) -> None:
    _draw_page_chrome(
        c,
        1,
        "LensPilot — End-to-End Agent Workflow (Prompt to Result)",
        "Complete execution path from user prompt through Privacy Agent, LangGraph loops, tool & security checks, human approval, and sandbox publication.",
    )

    # ---- Phase 1 band: Prompt -> RUN_GRAPH -> Privacy Agent <-> Sandbox ----
    _draw_round_box(c, 24, 434, 744, 114, fill=FILL_BG, stroke=BORDER, radius=6, line_width=0.9, dashed=True)
    c.saveState()
    c.setFillColor(SLATE)
    c.setFont("Helvetica-Bold", 7.0)
    c.drawString(32, 537, "PHASE 1 — PROMPT INTAKE, RUN INITIALIZATION & PRIVACY PRE-REVIEW (AGENT 1)")
    c.restoreState()

    _draw_header_box(
        c, 32, 444, 134, 86,
        "1. Prompt & Agent.start()",
        [
            "**Input:** UI or EvalRunner prompt",
            "**Validate:** non-empty, <= 2000 chars",
            "**Init:** AgentState (IDLE -> RUNNING)",
            "messages = [{role: user, request}]",
            "**Emit:** run_started -> trace.jsonl",
            "**Save:** var/runs/<run_id>/state.json",
        ],
        FILL_HUMAN, AMBER, badge="UI / API"
    )

    _draw_header_box(
        c, 188, 444, 152, 86,
        "2. RUN_GRAPH Entry",
        [
            "**Call:** Agent.run(run_id)",
            "**Graph:** START -> privacy_review",
            "   -> turn (loops while RUNNING)",
            "**Bound:** recursion_limit =",
            "   max_llm_calls + 2 (default 14)",
            "**Privacy:** state = status/counts only",
        ],
        FILL_CODE, SLATE, badge="LangGraph"
    )

    _draw_header_box(
        c, 362, 442, 240, 90,
        "3. Agent 1: Privacy Agent (privacy_review)",
        [
            "**When:** once before 1st LLM call (if enabled)",
            "**PRIVACY_GRAPH:** next_photo -> inspect_photo -> record",
            "**Limit:** up to MAX_PHOTOS = 10 gp_* photos / run",
            "**Model:** Local Ollama qwen3-vl:8b (localhost:11434)",
            "**Output:** strict PhotoReport JSON (10 safety flags)",
            "**Code decides:** decide_privacy() -> publishable | private",
        ],
        FILL_MODEL, PURPLE, badge="Vision"
    )

    _draw_header_box(
        c, 624, 444, 136, 86,
        "Sandbox Catalog",
        [
            "**Demo:** restaurant & interior",
            "**Imports:** gp_<hash> (no EXIF)",
            "**Default:** private / pending",
            "**Cleared:** visibility=public,",
            "   client_consent='at_approval'",
            "**Blocked:** title/desc withheld",
        ],
        FILL_SEC, TEAL, badge="Storage"
    )

    _draw_polyline_arrow(c, [(166, 487), (188, 487)], CHARCOAL, label="run_id", label_pos=(177, 496))
    _draw_polyline_arrow(c, [(340, 487), (362, 487)], SLATE)
    _draw_polyline_arrow(c, [(602, 498), (624, 498)], TEAL)
    _draw_polyline_arrow(c, [(624, 476), (602, 476)], TEAL)

    # ---- Phase 2 band: Portfolio Agent Turn Loop ----
    _draw_round_box(c, 24, 214, 744, 210, fill=FILL_BG, stroke=SLATE, radius=6, line_width=1.1, dashed=True)
    c.saveState()
    c.setFillColor(NAVY)
    c.setFont("Helvetica-Bold", 7.0)
    c.drawString(32, 413, "PHASE 2 — PORTFOLIO AGENT LOOP (AGENT 2): RUN_GRAPH 'turn' -> Agent.step() -> TURN_GRAPH(action='step'), under _run_lock")
    c.restoreState()

    _draw_header_box(
        c, 36, 286, 128, 100,
        "4. check_budget",
        [
            "**Check before LLM call:**",
            "• llm_calls >= 12 (max)",
            "• active_seconds >= 180s",
            "• tokens >= 200,000",
            "**If hit:** emit limit_enforced,",
            "   status -> STOPPED_LIMIT",
            "**Else:** proceed to model",
        ],
        FILL_CODE, SLATE, badge="Node 1"
    )

    _draw_header_box(
        c, 188, 286, 166, 100,
        "5. call_model",
        [
            "**Call:** provider.next_turn()",
            "   Claude | OpenAI | Ollama | Mock",
            "**Input:** SYSTEM_PROMPT +",
            "   messages + 5 exposed tools",
            "**Track:** llm_calls += 1, tokens",
            "**Emit:** llm_call -> trace.jsonl",
            "**Append:** assistant turn to state",
        ],
        FILL_MODEL, PURPLE, badge="Node 2"
    )

    _draw_header_box(
        c, 378, 280, 214, 112,
        "6. run_tools (ToolRegistry.dispatch)",
        [
            "**Before each call:** steps >= max_steps (8)?",
            "**Guards:** duplicate READ, retry limit (<= 2),",
            "   non-retryable, one_proposal_at_a_time",
            "**Dispatch:** allowlist + expose_to_model + Pydantic",
            "**Tools:** list_photos, get_photo_metadata (wraps",
            "   untrusted text, hides gp_*), quality,",
            "   read_style_guide, prepare_publication",
            "**Post:** scan_for_injection(); steps += 1",
        ],
        FILL_SEC, TEAL, badge="Node 3"
    )

    _draw_header_box(
        c, 616, 286, 142, 100,
        "7. wait_for_human",
        [
            "**Trigger:** prepare_publication",
            "   succeeded (writes NOTHING)",
            "**Store:** Proposal + proposal_hash",
            "**Defer:** hold tool_result in",
            "   pending_tool_results",
            "**Set:** WAITING_FOR_APPROVAL",
            "**Exit:** RUN_GRAPH pauses cleanly",
        ],
        FILL_HUMAN, AMBER, badge="Node 4"
    )

    # Connection from Privacy Agent down into check_budget
    _draw_polyline_arrow(
        c,
        [(482, 442), (482, 430), (100, 430), (100, 386)],
        NAVY, width=1.3,
        label="turn loop starts (1st step)",
        label_pos=(290, 430),
        label_bg=white,
    )

    # Horizontal arrows across TURN_GRAPH
    _draw_polyline_arrow(c, [(164, 336), (188, 336)], SLATE, label="ok", label_pos=(176, 345))
    _draw_polyline_arrow(c, [(354, 336), (378, 336)], PURPLE, label="tools", label_pos=(366, 345))
    _draw_polyline_arrow(c, [(592, 336), (616, 336)], AMBER, label="proposal", label_pos=(604, 345))

    # Loop-back from run_tools top back to check_budget top (no proposal yet)
    _draw_polyline_arrow(
        c,
        [(485, 392), (485, 404), (118, 404), (118, 386)],
        SLATE, width=1.2,
        label="no proposal: append tool_results -> next turn (while RUNNING)",
        label_pos=(302, 404),
        label_bg=FILL_BG,
    )

    # Exit pills along bottom of Phase 2 (y=226..260)
    _draw_pill(c, 36, 224, 128, 34, "STOPPED_LIMIT", "budget exhausted", FILL_ERR, CRIMSON)
    _draw_polyline_arrow(c, [(100, 286), (100, 258)], CRIMSON, label="hit", label_pos=(112, 272), label_bg=FILL_BG)

    _draw_pill(c, 174, 224, 102, 34, "FAILED", "error / refusal / max_tok", FILL_ERR, CRIMSON)
    _draw_polyline_arrow(c, [(230, 286), (225, 258)], CRIMSON, label="fail", label_pos=(212, 272), label_bg=FILL_BG)

    _draw_pill(c, 286, 224, 128, 34, "COMPLETED", "final_result = model text", FILL_OK, EMERALD)
    _draw_polyline_arrow(c, [(310, 286), (350, 258)], EMERALD, label="no tool calls", label_pos=(348, 272), label_bg=FILL_BG)

    _draw_pill(c, 424, 224, 168, 34, "STOPPED_LIMIT / FAILED", "max_steps=8 | fatal | retries > 2", FILL_ERR, CRIMSON)
    _draw_polyline_arrow(c, [(508, 280), (508, 258)], CRIMSON, label="halt", label_pos=(524, 270), label_bg=FILL_BG)

    # ---- Phase 3 band: Human Checkpoint -> Publish -> Verify -> Final Result ----
    _draw_round_box(c, 24, 72, 744, 132, fill=FILL_BG, stroke=TEAL, radius=6, line_width=1.0, dashed=True)
    c.saveState()
    c.setFillColor(TEAL)
    c.setFont("Helvetica-Bold", 7.0)
    c.drawString(32, 193, "PHASE 3 — HUMAN APPROVAL CHECKPOINT, ORCHESTRATOR PUBLISH (action='publish') & FINAL RESPONSE")
    c.restoreState()

    # Right-to-left S-curve boxes
    _draw_header_box(
        c, 586, 98, 172, 88,
        "8. Human Approval UI",
        [
            "**Display:** photos, quality, captions",
            "**Consent:** extra check for 'at_approval'",
            "**Reject / Cancel:** -> CANCELLED",
            "**Approve:** Agent.approve(run_id, hash)",
            "**Guard:** verifies WAITING + exact",
            "   proposal_hash (else ApprovalMismatch)",
        ],
        FILL_HUMAN, AMBER, badge="Human Gate"
    )

    _draw_header_box(
        c, 384, 98, 178, 88,
        "9. Token Mint & publish",
        [
            "**TURN_GRAPH:** action='publish'",
            "**Check:** steps < max_steps (write counts)",
            "**Mint:** HMAC token (15m TTL, bound to",
            "   run_id + proposal_hash)",
            "**Exec:** orchestrator calls publish_photo",
            "   (re-verifies hash, token & check_proposal)",
        ],
        FILL_SEC, TEAL, badge="Orchestrator"
    )

    _draw_header_box(
        c, 200, 98, 162, 88,
        "10. Write & Verify on Disk",
        [
            "**Write:** sandbox/published/",
            "   <key>.json + image (idempotent)",
            "**Verify:** _verify_publication() checks",
            "   record, photo_id & image file",
            "**Resume:** append publish_result to",
            "   messages; status -> RUNNING",
        ],
        FILL_CODE, SLATE, badge="Verified"
    )

    _draw_header_box(
        c, 32, 98, 146, 88,
        "11. Final Summary & Result",
        [
            "**Resume:** RUN_GRAPH runs 1 final",
            "   call_model turn (sees publish result)",
            "**Output:** final_result text returned",
            "   & rendered in Workspace / Portfolio",
            "**Status:** COMPLETED (terminal)",
            "**Trace:** complete audit in trace.jsonl",
        ],
        FILL_OK, EMERALD, badge="Result"
    )

    # Vertical arrow from wait_for_human -> Human Approval UI
    _draw_polyline_arrow(
        c,
        [(687, 286), (687, 186)],
        AMBER, width=1.3,
        label="persisted pause (state.json)",
        label_pos=(687, 211),
        label_bg=white,
    )

    # Right-to-left arrows across Phase 3
    _draw_polyline_arrow(c, [(586, 142), (562, 142)], AMBER, label="Approve", label_pos=(574, 152), label_bg=FILL_BG)
    _draw_polyline_arrow(c, [(384, 142), (362, 142)], TEAL)
    _draw_polyline_arrow(c, [(200, 142), (178, 142)], EMERALD, label="final turn", label_pos=(189, 152), label_bg=FILL_BG)

    # Bottom terminal pills in Phase 3 (y=77..94)
    _draw_pill(c, 586, 75, 172, 18, "CANCELLED (reject / cancel)", None, FILL_ERR, CRIMSON)
    _draw_polyline_arrow(c, [(672, 98), (672, 93)], CRIMSON)

    _draw_pill(c, 224, 75, 338, 18, "FAILED / STOPPED_LIMIT (step cap, bad token, verify fail)", None, FILL_ERR, CRIMSON)
    _draw_polyline_arrow(c, [(473, 98), (473, 93)], CRIMSON)
    _draw_polyline_arrow(c, [(281, 98), (281, 93)], CRIMSON)

    # ---- Footer: Side Channels & Legend (y=22..64) ----
    _draw_round_box(c, 24, 20, 488, 44, fill=white, stroke=BORDER, radius=5, line_width=0.9)
    c.saveState()
    c.setFillColor(NAVY)
    c.setFont("Helvetica-Bold", 7.0)
    c.drawString(32, 53, "CONTINUOUS SIDE CHANNELS (EVERY OPERATION)")
    c.setFillColor(CHARCOAL)
    c.setFont("Helvetica", 6.4)
    c.drawString(32, 42, "• Persistence: Atomic JSON save to var/runs/<run_id>/state.json after every turn, approval, rejection, or stop (survives UI reruns).")
    c.drawString(32, 33, "• Local Trace: Structured events appended to trace.jsonl (secrets redacted) — used by UI Trace Inspector & EvalRunner.")
    c.drawString(32, 24, "• LangSmith (Opt-in): Off by default & under pytest. When LENSPILOT_LANGSMITH=1, uploads span timings/tokens only (inputs/outputs hidden).")
    c.restoreState()

    _draw_round_box(c, 520, 20, 248, 44, fill=white, stroke=BORDER, radius=5, line_width=0.9)
    c.saveState()
    c.setFillColor(NAVY)
    c.setFont("Helvetica-Bold", 7.0)
    c.drawString(528, 53, "COLOR LEGEND")
    legend_items = [
        (528, 38, FILL_HUMAN, AMBER, "Human / UI"),
        (606, 38, FILL_CODE, SLATE, "Orchestrator"),
        (690, 38, FILL_MODEL, PURPLE, "LLM / Vision"),
        (528, 24, FILL_SEC, TEAL, "Security / Tools"),
        (618, 24, FILL_OK, EMERALD, "Completed"),
        (692, 24, FILL_ERR, CRIMSON, "Halt / Fail"),
    ]
    for lx, ly, lfill, lstroke, ltext in legend_items:
        c.setFillColor(lfill)
        c.setStrokeColor(lstroke)
        c.setLineWidth(1.0)
        c.roundRect(lx, ly, 10, 8, 2, stroke=1, fill=1)
        c.setFillColor(CHARCOAL)
        c.setFont("Helvetica", 6.3)
        c.drawString(lx + 13, ly + 1.5, ltext)
    c.restoreState()


# ---------------------------------------------------------------------------
# PAGE 2: Internal Sub-Workflows, State Machine & Guardrails
# ---------------------------------------------------------------------------
def draw_page_2(c: canvas.Canvas) -> None:
    _draw_page_chrome(
        c,
        2,
        "Inside LensPilot — State Machine, Dual-Agent Pipeline & Security Controls",
        "Detailed view of AgentStatus transitions, Google Photos + Privacy Agent ingestion, 7-layer defense pipeline, and hard limits.",
    )

    # Panel 1 (Top-Left): AgentStatus State Machine
    p1x, p1y, p1w, p1h = 24, 296, 366, 250
    _draw_round_box(c, p1x, p1y, p1w, p1h, fill=FILL_BG, stroke=BORDER, radius=6, line_width=1.0)
    c.saveState()
    c.setFillColor(NAVY)
    c.setFont("Helvetica-Bold", 8.5)
    c.drawString(p1x + 10, p1y + p1h - 16, "1. Persisted State Machine (agent/state.py)")
    c.setFillColor(MUTED)
    c.setFont("Helvetica", 6.6)
    c.drawString(p1x + 10, p1y + p1h - 26, "Every transition is checked by ALLOWED_TRANSITIONS; terminal states cannot be left.")
    c.restoreState()

    _draw_pill(c, p1x + 14, p1y + 184, 58, 26, "IDLE", "initial", FILL_CODE, SLATE)
    _draw_pill(c, p1x + 112, p1y + 184, 86, 26, "RUNNING", "active turn loop", FILL_CODE, NAVY)
    _draw_pill(c, p1x + 236, p1y + 184, 118, 26, "WAITING_FOR_APPROVAL", "persisted pause", FILL_HUMAN, AMBER, font_size=6.4)

    # Terminal states row
    _draw_pill(c, p1x + 14, p1y + 48, 82, 28, "COMPLETED", "task_completed", FILL_OK, EMERALD)
    _draw_pill(c, p1x + 104, p1y + 48, 84, 28, "STOPPED_LIMIT", "steps/time/calls/tok", FILL_ERR, CRIMSON, font_size=6.6)
    _draw_pill(c, p1x + 196, p1y + 48, 76, 28, "FAILED", "fatal / verify fail", FILL_ERR, CRIMSON)
    _draw_pill(c, p1x + 280, p1y + 48, 76, 28, "CANCELLED", "reject / cancel", FILL_ERR, CRIMSON)

    # Transitions
    _draw_polyline_arrow(c, [(p1x + 72, p1y + 197), (p1x + 112, p1y + 197)], SLATE, label="start()", label_pos=(p1x + 92, p1y + 206), label_bg=FILL_BG)
    _draw_polyline_arrow(c, [(p1x + 198, p1y + 202), (p1x + 236, p1y + 202)], AMBER, label="propose", label_pos=(p1x + 217, p1y + 211), label_bg=FILL_BG)
    _draw_polyline_arrow(c, [(p1x + 236, p1y + 189), (p1x + 198, p1y + 189)], EMERALD, label="approve", label_pos=(p1x + 217, p1y + 178), label_bg=FILL_BG)

    # RUNNING -> terminal states
    _draw_polyline_arrow(c, [(p1x + 130, p1y + 184), (p1x + 55, p1y + 76)], EMERALD, label="no tools", label_pos=(p1x + 78, p1y + 138), label_bg=FILL_BG)
    _draw_polyline_arrow(c, [(p1x + 148, p1y + 184), (p1x + 146, p1y + 76)], CRIMSON, label="limit", label_pos=(p1x + 135, p1y + 126), label_bg=FILL_BG)
    _draw_polyline_arrow(c, [(p1x + 168, p1y + 184), (p1x + 220, p1y + 76)], CRIMSON, label="fatal", label_pos=(p1x + 182, p1y + 126), label_bg=FILL_BG)
    _draw_polyline_arrow(c, [(p1x + 188, p1y + 184), (p1x + 296, p1y + 76)], CRIMSON, label="cancel", label_pos=(p1x + 252, p1y + 138), label_bg=FILL_BG)

    # WAITING -> terminal states
    _draw_polyline_arrow(c, [(p1x + 254, p1y + 184), (p1x + 168, p1y + 76)], CRIMSON, dashed=True)
    _draw_polyline_arrow(c, [(p1x + 278, p1y + 184), (p1x + 244, p1y + 76)], CRIMSON, dashed=True)
    _draw_polyline_arrow(c, [(p1x + 318, p1y + 184), (p1x + 318, p1y + 76)], CRIMSON, label="reject/cancel", label_pos=(p1x + 324, p1y + 114), label_bg=FILL_BG)

    c.saveState()
    c.setFillColor(MUTED)
    c.setFont("Helvetica", 6.3)
    c.drawString(p1x + 14, p1y + 22, "• Double-clicks / Streamlit reruns are safe: _run_lock(run_id) serializes steps & approve()")
    c.drawString(p1x + 14, p1y + 12, "• WAITING_FOR_APPROVAL -> COMPLETED directly is forbidden; publish must return to RUNNING first.")
    c.restoreState()

    # Panel 2 (Top-Right): Google Photos Import & Privacy Agent
    p2x, p2y, p2w, p2h = 402, 296, 366, 250
    _draw_round_box(c, p2x, p2y, p2w, p2h, fill=FILL_BG, stroke=BORDER, radius=6, line_width=1.0)
    c.saveState()
    c.setFillColor(NAVY)
    c.setFont("Helvetica-Bold", 8.5)
    c.drawString(p2x + 10, p2y + p2h - 16, "2. Google Photos Import & Privacy Agent (importers/, privacy_agent.py)")
    c.setFillColor(MUTED)
    c.setFont("Helvetica", 6.6)
    c.drawString(p2x + 10, p2y + p2h - 26, "Separation of privilege: Privacy Agent sees pixels only; Portfolio Agent sees metadata only.")
    c.restoreState()

    _draw_header_box(
        c, p2x + 12, p2y + 136, 162, 74,
        "A. Google Photos Picker",
        [
            "• OAuth scope: photospicker.readonly",
            "• Host check: *.googleusercontent.com",
            "• No redirects, <= 25 MB, max 10 items",
            "• clean_jpeg(): strips EXIF, GPS & text",
            "• Saved as gp_<hash>: private / pending",
        ],
        FILL_SEC, TEAL
    )
    _draw_header_box(
        c, p2x + 192, p2y + 136, 162, 74,
        "B. PRIVACY_GRAPH (Agent 1)",
        [
            "• next_photo -> inspect_photo -> record",
            "• Local Ollama qwen3-vl:8b ONLY",
            "• Refuses non-localhost vision URLs",
            "• Strict PhotoReport JSON schema",
            "• Any error/cut-off -> stays private",
        ],
        FILL_MODEL, PURPLE
    )
    _draw_polyline_arrow(c, [(p2x + 174, p2y + 173), (p2x + 192, p2y + 173)], TEAL)

    _draw_header_box(
        c, p2x + 12, p2y + 38, 342, 80,
        "C. Deterministic Policy Decision (security/policy.py::decide_privacy)",
        [
            "• **Private if ANY flag is true:** possible_minor, nudity_or_swimwear, identity_or_bank_document,",
            "   readable_personal_text, medical_situation, violence_or_distress, alcohol_or_drugs,",
            "   bedroom_or_bathroom, instructions_in_picture, unsure, or check_title/check_description fails.",
            "• **Publishable (if all clear):** visibility='public', client_consent='at_approval'.",
            "• **Human override wins:** 'Import photos' UI can manually approve/block or reset review.",
        ],
        FILL_CODE, SLATE
    )
    _draw_polyline_arrow(c, [(p2x + 273, p2y + 136), (p2x + 273, p2y + 118)], PURPLE)

    c.saveState()
    c.setFillColor(MUTED)
    c.setFont("Helvetica", 6.3)
    c.drawString(p2x + 14, p2y + 16, "• Portfolio Agent never sees pixels or blocked gp_* titles/descriptions ('Blocked photo').")
    c.restoreState()

    # Panel 3 (Bottom-Left): 7-Layer Defense-in-Depth Pipeline
    p3x, p3y, p3w, p3h = 24, 24, 366, 258
    _draw_round_box(c, p3x, p3y, p3w, p3h, fill=FILL_BG, stroke=BORDER, radius=6, line_width=1.0)
    c.saveState()
    c.setFillColor(NAVY)
    c.setFont("Helvetica-Bold", 8.5)
    c.drawString(p3x + 10, p3y + p3h - 16, "3. Structural Defenses Inside Every Tool & Publish Call")
    c.setFillColor(MUTED)
    c.setFont("Helvetica", 6.6)
    c.drawString(p3x + 10, p3y + p3h - 26, "Code enforces every security boundary; the LLM can only choose arguments within schemas.")
    c.restoreState()

    layers = [
        ("L1  Untrusted Data Isolation", "Descriptions, style guide & imported text wrapped in <<<UNTRUSTED_DATA>>>; EXIF/GPS stripped.", FILL_SEC, TEAL),
        ("L2  Registry Allowlist", "publish_photo has expose_to_model=False; model calls to it fail with tool_not_allowed.", FILL_CODE, SLATE),
        ("L3  Strict Pydantic Schemas", "Extra fields forbidden; PhotoId regex, 1-10 IDs, 1-5 proposal items, allowed collections.", FILL_CODE, SLATE),
        ("L4  Deterministic Policy Guard", "check_proposal() verifies public + consent + clean review + check_caption() (15-220 chars).", FILL_SEC, TEAL),
        ("L5  Injection & Text Scanning", "scan_for_injection() & hidden-char/URL/markup checks on tool outputs, captions & titles.", FILL_MODEL, PURPLE),
        ("L6  Cryptographic Approval Gate", "HMAC-SHA256 token bound to (run_id, proposal_hash, issued_at) with 15m TTL.", FILL_HUMAN, AMBER),
        ("L7  Idempotent Verified Write", "Deterministic key per (collection, photo_id); _verify_publication() checks file on disk.", FILL_OK, EMERALD),
    ]
    ly = p3y + p3h - 62
    for ltitle, ldesc, lfill, lstroke in layers:
        _draw_round_box(c, p3x + 12, ly, p3w - 24, 26, fill=lfill, stroke=lstroke, radius=4, line_width=0.9)
        c.saveState()
        c.setFillColor(lstroke)
        c.setFont("Helvetica-Bold", 6.8)
        c.drawString(p3x + 18, ly + 15.5, ltitle)
        c.setFillColor(CHARCOAL)
        c.setFont("Helvetica", 6.2)
        c.drawString(p3x + 18, ly + 5.5, ldesc)
        c.restoreState()
        ly -= 31

    # Panel 4 (Bottom-Right): Hard Limits, Tools & Privilege Matrix
    p4x, p4y, p4w, p4h = 402, 24, 366, 258
    _draw_round_box(c, p4x, p4y, p4w, p4h, fill=FILL_BG, stroke=BORDER, radius=6, line_width=1.0)
    c.saveState()
    c.setFillColor(NAVY)
    c.setFont("Helvetica-Bold", 8.5)
    c.drawString(p4x + 10, p4y + p4h - 16, "4. Budgets, Tool Inventory & Privilege Separation")
    c.restoreState()

    # Sub-box A: Hard Limits table
    _draw_header_box(
        c, p4x + 12, p4y + 132, 342, 98,
        "Hard Execution Limits (agent/config.py::Limits)",
        [
            "**max_steps = 8:** every tool attempt (success, error, blocked, retry, publish) counts",
            "**max_llm_calls = 12:** hard cap on model turns (graph recursion_limit = max + 2)",
            "**max_tool_retries = 2:** identical failed call key capped; non-retryable blocked at 1",
            "**max_active_seconds = 180s:** execution wall time (excludes waiting for human approval)",
            "**max_total_tokens = 200,000:** optional token budget checked before each model call",
            "**MAX_REQUEST_CHARS = 2,000**  |  **PrivacyAgent MAX_PHOTOS = 10/run**",
        ],
        white, NAVY
    )

    # Sub-box B: Tools & Privilege Separation
    _draw_header_box(
        c, p4x + 12, p4y + 14, 342, 108,
        "Tool Access & Dual-Agent Privilege Matrix",
        [
            "**Portfolio Agent (READ):** list_photos, get_photo_metadata, evaluate_photo_quality, read_style_guide",
            "**Portfolio Agent (PROPOSE):** prepare_publication (validates & hashes; writes nothing)",
            "**Orchestrator Only (WRITE):** publish_photo (requires valid HMAC approval token)",
            "**Privacy Agent (VISION):** reads pending gp_* images -> writes privacy_review decision only",
            "**Human User (GATE):** imports Google Photos, overrides privacy, approves/rejects proposals",
            "**Isolation:** EvalRunner & unit tests pass data_dir -> demo catalog only, PrivacyAgent=None",
        ],
        white, SLATE
    )


def build_pdf(output_path: Path) -> None:
    c = canvas.Canvas(str(output_path), pagesize=landscape(letter))
    c.setTitle("LensPilot End-to-End Agent Workflow")
    c.setAuthor("LensPilot Team")
    draw_page_1(c)
    c.showPage()
    draw_page_2(c)
    c.showPage()
    c.save()


if __name__ == "__main__":
    out = Path(__file__).resolve().parent / "agent_workflow.pdf"
    build_pdf(out)
    print(f"Wrote {out} ({out.stat().st_size} bytes)")
