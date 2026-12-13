"""Generate hackathon evaluation artifacts:
1. submission/Sol_Aavanam_Pitch_Deck.pptx (native 16:9 PowerPoint with speaker notes)
2. submission/Sol_Aavanam_Pitch_Deck.pdf  (matching 16:9 landscape vector PDF)
3. submission/Sol_Aavanam_Evaluation_Brief.pdf (A4 2-page judge handout PDF)

Also copies deliverables into docs/assets/ for GitHub Pages download.
Uses only Python's standard library so it is reproducible anywhere.
"""
from __future__ import annotations

import shutil
from pathlib import Path
from xml.sax.saxutils import escape
import zipfile

ROOT = Path(__file__).resolve().parent.parent
SUBMISSION_DIR = ROOT / "submission"
DOCS_ASSETS_DIR = ROOT / "docs" / "assets"


# ---------------------------------------------------------------------------
# Slide content (aligned 1:1 with the Scaler + Wispr Hackathon 4x25% rubric)
# ---------------------------------------------------------------------------

SLIDES = [
    {
        "badge": "SCALER + WISPR HACKATHON  |  VOICE-FIRST REGIONAL LEGAL DOCS",
        "title": "Sol Aavanam",
        "subtitle": "Speak in your own language. Get a typed, print-ready document.",
        "kind": "hero",
        "highlights": [
            ("4 Indian Languages", "Tamil, Telugu, Hindi & Kannada voice + UI"),
            ("5 Legal Formats + Custom", "Rental, Police Complaint, Petition, Sale, Address + Shop Templates"),
            ("LangGraph + Sarvam AI", "saaras:v4 STT, sarvam-105b extraction, bulbul:v3 Read Aloud"),
            ("117 Automated Tests", "86 pytest + 31 Node.js tests + 6-case offline/live eval suite"),
        ],
        "notes": (
            "Hook (20s): Outside every registrar office, taluk office, and police station in India, "
            "drafting a regional-language document takes two people: one dictates, another types. "
            "Sol Aavanam turns spoken regional speech into a formatted, grounded, print-ready document."
        ),
    },
    {
        "badge": "25% RUBRIC  |  PROBLEM & MARKET OPPORTUNITY",
        "title": "The Two-Person Regional Document Bottleneck",
        "subtitle": "Millions speak Tamil, Telugu, Hindi, or Kannada fluently -- very few can type official scripts cleanly.",
        "kind": "cards",
        "cards": [
            {
                "head": "Who Faces This Pain",
                "accent": "0F766E",
                "bullets": [
                    "Citizens needing rental deeds, police complaints, or petitions",
                    "Regional typing centres, e-Sevai / CSC operators & advocates' clerks",
                    "Currently requires paying a typist, waiting in queues, and manual rework",
                ],
            },
            {
                "head": "Why Current Tools Fail",
                "accent": "B45309",
                "bullets": [
                    "Phone voice typing produces messy text with no legal format or blanks",
                    "Online portals (e.g. IndiaFilings Rs. 1,899+GST) target English metro users",
                    "People speak out of order, omit dates/witnesses, and use colloquial slang",
                ],
            },
            {
                "head": "Unit Economics & Market Size",
                "accent": "4F46E5",
                "bullets": [
                    "Sarvam cost: ~Rs. 3-5/doc (7 min audio @ Rs. 0.49/min + <Rs. 0.50 LLM)",
                    "Typical shop charge: Rs. 20-100+/doc -> strong gross margin",
                    "10 docs/day x 25 days @ Rs. 20 = Rs. 5,000/mo/shop (20 shops = Rs. 1L/mo)",
                ],
            },
        ],
        "footer": "Evidence: Built from real Tamil register-office workflows; 5 common civic & legal formats mapped across 4 languages.",
        "notes": (
            "Problem & Market (45s): Focus on the two-person friction outside registrar offices. "
            "Mention unit economics: Rs. 3-5 Sarvam AI cost per document vs Rs. 20-100+ typist fee, "
            "and why typing centres and e-Sevai shops are our immediate beachhead."
        ),
    },
    {
        "badge": "25% RUBRIC  |  COMPETITIVE EDGE & ADOPTION POTENTIAL",
        "title": "Sell TO the Typist First -- Don't Fight Them",
        "subtitle": "B2B2C distribution through typing centres, paired with shop-owned custom templates.",
        "kind": "table_and_cards",
        "table": {
            "headers": ["Alternative", "What It Does", "Sol Aavanam Edge"],
            "rows": [
                ["Human Typist", "Knows local formats; slow manual entry", "Makes typists 3x faster; they keep walk-in customers"],
                ["Phone Voice Typing", "Raw speech-to-text, no structure", "Structured fields, legal boilerplate, formal rewrite"],
                ["PleadEasy (Rs. 499/mo)", "Voice-to-court-drafts for advocates", "Serves everyday civic/shop docs & multi-language"],
                ["Online Rental Portals", "Rs. 1,899+GST fixed English forms", "Draft-only from Rs. 20-49; regional-first voice"],
                ["TNREGINET Online", "Govt deed portal (registrable deeds)", "Covers complaints, petitions, rentals & shop formats"],
            ],
        },
        "cards": [
            {
                "head": "Why Shops Adopt",
                "accent": "0F766E",
                "bullets": [
                    "Paste any shop's existing format -> AI turns blanks into voice fields without rewriting text",
                    "Public template sharing earns usage credits (typist portal + SQLite ledger)",
                ],
            },
            {
                "head": "Pricing & Go-To-Market",
                "accent": "4F46E5",
                "bullets": [
                    "Operator Packs (Rs. 499 / 25 docs) -> Pay-per-doc (Rs. 49) -> Shop SaaS (Rs. 999/mo)",
                    "GTM: Visit 10-15 typing centres -> 5 free shop pilots -> convert to paid packs",
                ],
            },
        ],
        "notes": (
            "Competitive Edge (45s): Instead of trying to acquire one-off citizens via ads, we sell to "
            "typing centres who already have footfall, printers, and domain review. Custom pasted templates "
            "create high switching costs, and public template credits incentivize sharing."
        ),
    },
    {
        "badge": "25% RUBRIC  |  TECHNICAL DEPTH (1/2)",
        "title": "Voice-First LangGraph Pipeline (Not a Wrapper)",
        "subtitle": "End-to-end audio compression, smart batch routing, stateful follow-up interviews & zero-hallucination formatting.",
        "kind": "pipeline",
        "steps": [
            ("1. Browser Audio", "PCM Worklet + WAV silence trimmer cuts pauses to ~0.3s so long pauses don't break sentences (up to 10 min main / 2 min field mic)."),
            ("2. Smart STT Routing", "Sarvam saaras:v4 quick API (<=29s) or automatic batch job polling (>29s) with registrar-office vocabulary hints."),
            ("3. Reviewed Grammar", "Optional word-by-word diff (correction.py); auto-rejects edits that alter digits or change length drastically."),
            ("4. LangGraph Flow", "Stateful StateGraph (flow.py) extracts fields via sarvam-105b, pauses via interrupt() for up to 5 grouped follow-ups, & resumes."),
            ("5. Deterministic Output", "Fixed template clauses + IST relative dates + computed rental end_date + Indian lakhs/crores in words + OOXML .docx + A4 PDF."),
        ],
        "footer": "Key Innovation: Colloquial-to-official persona rewriting turns casual speech/Tanglish into formal first-person or third-person regional prose.",
        "notes": (
            "Technical Depth 1 (50s): Walk through the 5 stages. Emphasize that pauses broke STT sentences "
            "until we built client-side silence trimming, and recordings >29s seamlessly switch to Sarvam batch jobs. "
            "LangGraph interrupt/resume handles missing fields without re-extracting the full transcript."
        ),
    },
    {
        "badge": "25% RUBRIC  |  TECHNICAL DEPTH (2/2)",
        "title": "Grounding, Safety Guardrails & Full-Stack Engineering",
        "subtitle": "Built for high-stakes names, survey numbers, legal boilerplate integrity, and public deployment safety.",
        "kind": "cards",
        "cards": [
            {
                "head": "Anti-Hallucination Grounding",
                "accent": "0F766E",
                "bullets": [
                    "Restores split compound numbers (e.g. survey 112/3 if LLM drops /3)",
                    "Indic virama-aware 'Check this' flags on names, amounts, dates & long text",
                    "Source-sentence attribution shown beside each extracted field",
                    "Strict sale clauses (forfeiture / double refund) OFF by default",
                ],
            },
            {
                "head": "Security & Cost Controls",
                "accent": "B45309",
                "bullets": [
                    "Per-IP rate limiter, daily INR spending cap & optional X-Access-Code",
                    "Prompt-injection guards on pasted custom templates (8K char / 40 field cap)",
                    "Scrypt-hashed typist auth, HttpOnly cookies & idempotent credit_events",
                ],
            },
            {
                "head": "Verification & Export Stack",
                "accent": "4F46E5",
                "bullets": [
                    "Pure-Python OOXML .docx generator (app/docx_export.py, zero C deps)",
                    "Sarvam bulbul:v3 chunked Read-Aloud TTS for audio verification",
                    "86 Python tests + 31 Node.js tests + 6-case eval harness (100% passing)",
                ],
            },
        ],
        "notes": (
            "Technical Depth 2 (40s): Highlight survey number restoration (112/3 vs 112 means different land!), "
            "Indic virama normalization in grounding.py, strict separation of fixed template clauses from LLM field extraction, "
            "and our 117 passing tests + eval suite."
        ),
    },
    {
        "badge": "25% RUBRIC  |  RISKS, LIMITATIONS & MITIGATION",
        "title": "Honest Limitations & Concrete Mitigations",
        "subtitle": "We treat legal drafting and regional AI with discipline -- every risk has an architectural or operational control.",
        "kind": "table",
        "table": {
            "headers": ["Risk / Limitation", "Impact", "Current Control & Next Mitigation"],
            "rows": [
                ["Unreviewed legal templates", "Wrong clause erodes user trust", "'Draft only' notice; launch Tamil-only (5 formats) with lawyer review badge"],
                ["AI swaps (owner vs tenant) & noise", "Silent factual error in document", "'Check this' flags, source sentences, Read Aloud TTS; build 50-100 audio eval set"],
                ["Citizen data privacy (DPDP 2027)", "PII in audio/text sent to AI", "Sarvam training opt-out, zero transcript DB (ephemeral memory), consent & clear controls"],
                ["Single-vendor & API credit drain", "Downtime or public link abuse", "Rate limit + daily INR spend cap + access code; provider-abstracted client modules"],
                ["Desktop-first POC UX", "Individuals arrive on mobile", "B2B typing-centre desktop launch first; mobile responsive recording in Phase 2"],
            ],
        },
        "notes": (
            "Risks & Challenges (35s): Judges award 25% here. Be transparent: templates haven't had lawyer sign-off yet, "
            "and accuracy across noisy shop accents isn't benchmarked on 100 samples yet. Show our exact controls: "
            "Check This flags, Read Aloud audio review, rate/spend caps, and lawyer-reviewed Tamil pilot."
        ),
    },
    {
        "badge": "LIVE DEMO SCRIPT  |  ROUND 1 (4 MIN) & ROUND 2 (6 MIN)",
        "title": "Live Demo: Speak -> Follow-Up -> Print & Export",
        "subtitle": "Remember: our deck supports the live demo -- here is the exact end-to-end flow.",
        "kind": "pipeline",
        "steps": [
            ("1. Pick Format & Language", "Select Tamil + House Rental Agreement; show 'What to mention' checklist & English/Tamil UI toggle."),
            ("2. Colloquial Voice Input", "Dictate rental terms naturally, intentionally omitting start_date and witness names."),
            ("3. LangGraph Follow-Up", "App pauses before Document view, asks missing start_date & term -> answer by voice ('next month 1st for 12 months')."),
            ("4. Grounded Live Preview", "Inspect calculated end_date, Indian rupees in words, 'Check this' flags & source sentences."),
            ("5. Export, Read Aloud & Custom", "Read Aloud in Tamil (bulbul:v3), print A4 PDF / download .docx, & demo Paste-Your-Own-Format typist template."),
        ],
        "footer": "Offline Backup: GitHub Pages Evaluation Hub includes an interactive client-side simulator across Tamil, Telugu, Hindi & Kannada.",
        "notes": (
            "Demo Walkthrough (30s intro before switching to live app): Walk through these exact 5 steps in the browser. "
            "Keep the backup interactive simulator ready in case venue Wi-Fi or Sarvam latency spikes."
        ),
    },
    {
        "badge": "EXECUTION ROADMAP  |  WEEKS 1-12 & EVALUATION LINKS",
        "title": "From Hackathon POC to Revenue-Generating Pilot",
        "subtitle": "Clear 12-week validation milestones before scaling across states and languages.",
        "kind": "cards",
        "cards": [
            {
                "head": "Weeks 1-5: Ground Truth",
                "accent": "0F766E",
                "bullets": [
                    "Visit 10-15 typing centres; collect 5 real shop formats",
                    "Lawyer & native-reader review of Tamil templates",
                    "50-100 noisy audio eval set (>=95% name/number accuracy)",
                ],
            },
            {
                "head": "Weeks 6-12: Pilot & Monetize",
                "accent": "4F46E5",
                "bullets": [
                    "Free pilot in 5 shops (target: >=3 weekly active shops)",
                    "Measure documents printed/week & field edit rate",
                    "Launch Rs. 499/25-doc packs & public template credits",
                ],
            },
            {
                "head": "Evaluation Links",
                "accent": "B45309",
                "bullets": [
                    "GitHub Repo: github.com/Riyasyacub/sol_aavanam",
                    "GitHub Pages Hub: riyasyacub.github.io/sol_aavanam/",
                    "Run Locally: docker compose up --build (port 8000)",
                ],
            },
        ],
        "footer": "Thank you! Ready for live demo and Q&A.",
        "notes": (
            "Closing (15s): Summarize the 12-week path from 5 pilot shops to paid document packs, "
            "and invite the jury to try the GitHub Pages evaluation hub and live prototype."
        ),
    },
]


# ---------------------------------------------------------------------------
# Pure-Python PDF 1.4 Vector Generator (WinAnsi safe)
# ---------------------------------------------------------------------------

def _pdf_safe(text: str) -> str:
    replacements = {
        "\u2014": "--",
        "\u2013": "-",
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2022": "*",
        "\u2192": "->",
        "\u2265": ">=",
        "\u2264": "<=",
        "\u20b9": "Rs. ",
    }
    for src, dst in replacements.items():
        text = text.replace(src, dst)
    cleaned = "".join(ch if 32 <= ord(ch) <= 126 else " " for ch in text)
    return cleaned.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _wrap_text(text: str, max_chars: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    cur = ""
    for w in words:
        candidate = f"{cur} {w}".strip()
        if len(candidate) <= max_chars:
            cur = candidate
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines or [""]


def _hex_rgb(hex_str: str) -> tuple[float, float, float]:
    h = hex_str.lstrip("#")
    return (int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0)


class PdfCanvas:
    def __init__(self, width: float, height: float):
        self.w = width
        self.h = height
        self.ops: list[str] = []

    def rect(self, x: float, y_top: float, w: float, h: float, fill: str | None = None, stroke: str | None = None, lw: float = 1.0):
        y = self.h - y_top - h
        parts: list[str] = ["q"]
        if fill:
            r, g, b = _hex_rgb(fill)
            parts.append(f"{r:.3f} {g:.3f} {b:.3f} rg")
        if stroke:
            r, g, b = _hex_rgb(stroke)
            parts.append(f"{r:.3f} {g:.3f} {b:.3f} RG {lw:.2f} w")
        parts.append(f"{x:.2f} {y:.2f} {w:.2f} {h:.2f} re")
        if fill and stroke:
            parts.append("B")
        elif fill:
            parts.append("f")
        else:
            parts.append("S")
        parts.append("Q")
        self.ops.append(" ".join(parts))

    def text(self, x: float, y_top: float, s: str, size: float = 12, bold: bool = False, color: str = "0F172A"):
        y = self.h - y_top - size * 0.85
        r, g, b = _hex_rgb(color)
        font = "/F2" if bold else "/F1"
        self.ops.append(
            f"BT {font} {size:.1f} Tf {r:.3f} {g:.3f} {b:.3f} rg 1 0 0 1 {x:.2f} {y:.2f} Tm ({_pdf_safe(s)}) Tj ET"
        )

    def wrapped(self, x: float, y_top: float, s: str, max_chars: int, size: float = 11, leading: float = 15, bold: bool = False, color: str = "334155") -> float:
        y = y_top
        for line in _wrap_text(s, max_chars):
            self.text(x, y, line, size=size, bold=bold, color=color)
            y += leading
        return y

    def stream(self) -> bytes:
        return "\n".join(self.ops).encode("latin-1")


def compile_pdf(pages: list[PdfCanvas]) -> bytes:
    objects: list[bytes] = []

    def add_obj(body: bytes) -> int:
        objects.append(body)
        return len(objects)

    f1 = add_obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    f2 = add_obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>")

    page_ids: list[int] = []
    pages_placeholder_id = add_obj(b"")  # replaced below

    for p in pages:
        raw = p.stream()
        content_id = add_obj(
            f"<< /Length {len(raw)} >>\nstream\n".encode("ascii") + raw + b"\nendstream"
        )
        page_id = add_obj(
            (
                f"<< /Type /Page /Parent {pages_placeholder_id} 0 R "
                f"/MediaBox [0 0 {p.w:.0f} {p.h:.0f}] "
                f"/Resources << /Font << /F1 {f1} 0 R /F2 {f2} 0 R >> >> "
                f"/Contents {content_id} 0 R >>"
            ).encode("ascii")
        )
        page_ids.append(page_id)

    kids = " ".join(f"{pid} 0 R" for pid in page_ids)
    objects[pages_placeholder_id - 1] = (
        f"<< /Type /Pages /Count {len(page_ids)} /Kids [ {kids} ] >>"
    ).encode("ascii")
    catalog_id = add_obj(f"<< /Type /Catalog /Pages {pages_placeholder_id} 0 R >>".encode("ascii"))

    out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = [0]
    for idx, obj in enumerate(objects, start=1):
        offsets.append(len(out))
        out.extend(f"{idx} 0 obj\n".encode("ascii"))
        out.extend(obj)
        out.extend(b"\nendobj\n")

    xref_pos = len(out)
    out.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    out.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        out.extend(f"{off:010d} 00000 n \n".encode("ascii"))
    out.extend(
        (
            f"trailer\n<< /Size {len(objects) + 1} /Root {catalog_id} 0 R >>\n"
            f"startxref\n{xref_pos}\n%%EOF\n"
        ).encode("ascii")
    )
    return bytes(out)


def render_deck_pdf() -> bytes:
    # 16:9 widescreen points: 960 x 540
    W, H = 960.0, 540.0
    pages: list[PdfCanvas] = []

    for idx, slide in enumerate(SLIDES, start=1):
        c = PdfCanvas(W, H)
        is_hero = slide["kind"] == "hero"
        c.rect(0, 0, W, H, fill="0F172A" if is_hero else "F8FAFC")

        # Top accent stripe
        c.rect(0, 0, W, 6, fill="14B8A6")

        # Badge pill
        c.rect(48, 30, 475, 22, fill="1E293B" if is_hero else "E2E8F0")
        c.text(58, 36, slide["badge"], size=9.5, bold=True, color="5EEAD4" if is_hero else "0F766E")

        # Title & subtitle
        c.text(
            48,
            68,
            slide["title"],
            size=34 if is_hero else 24,
            bold=True,
            color="FFFFFF" if is_hero else "0F172A",
        )
        c.wrapped(
            48,
            112 if is_hero else 102,
            slide["subtitle"],
            max_chars=82 if is_hero else 96,
            size=15 if is_hero else 12.5,
            leading=20 if is_hero else 17,
            color="CBD5E1" if is_hero else "475569",
        )

        if slide["kind"] == "hero":
            y_start = 185
            box_w = 418
            box_h = 122
            for i, (head, desc) in enumerate(slide["highlights"]):
                col = i % 2
                row = i // 2
                bx = 48 + col * (box_w + 28)
                by = y_start + row * (box_h + 22)
                c.rect(bx, by, box_w, box_h, fill="1E293B", stroke="334155")
                c.rect(bx, by, 6, box_h, fill="14B8A6")
                c.text(bx + 20, by + 20, head, size=15, bold=True, color="5EEAD4")
                c.wrapped(bx + 20, by + 48, desc, max_chars=48, size=12, leading=17, color="E2E8F0")

        elif slide["kind"] == "cards":
            cards = slide["cards"]
            gap = 20
            cw = (W - 96 - gap * (len(cards) - 1)) / len(cards)
            cy = 152
            ch = 305
            for i, card in enumerate(cards):
                cx = 48 + i * (cw + gap)
                c.rect(cx, cy, cw, ch, fill="FFFFFF", stroke="CBD5E1")
                c.rect(cx, cy, cw, 6, fill=card["accent"])
                c.text(cx + 16, cy + 20, card["head"], size=14, bold=True, color="0F172A")
                by = cy + 52
                for b in card["bullets"]:
                    c.text(cx + 16, by, "*", size=12, bold=True, color=card["accent"])
                    by = c.wrapped(cx + 28, by, b, max_chars=34, size=11, leading=15, color="334155") + 10

        elif slide["kind"] == "table_and_cards":
            tbl = slide["table"]
            tx, ty, tw = 48, 142, 540
            row_h = 46
            c.rect(tx, ty, tw, 30, fill="0F172A")
            col_w = [145, 185, 210]
            cx = tx
            for h_txt, w_col in zip(tbl["headers"], col_w):
                c.text(cx + 8, ty + 9, h_txt, size=10, bold=True, color="FFFFFF")
                cx += w_col
            for r_i, row in enumerate(tbl["rows"]):
                ry = ty + 30 + r_i * row_h
                c.rect(tx, ry, tw, row_h, fill="FFFFFF" if r_i % 2 == 0 else "F1F5F9", stroke="E2E8F0", lw=0.6)
                cx = tx
                for c_i, (cell, w_col) in enumerate(zip(row, col_w)):
                    c.wrapped(cx + 8, ry + 8, cell, max_chars=int(w_col / 6.2), size=9.5, leading=12.5, bold=(c_i == 0), color="0F172A" if c_i == 0 else "334155")
                    cx += w_col

            rx = 608
            rw = W - 48 - rx
            for c_i, card in enumerate(slide["cards"]):
                ry = 142 + c_i * 158
                rh = 144
                c.rect(rx, ry, rw, rh, fill="FFFFFF", stroke="CBD5E1")
                c.rect(rx, ry, rw, 5, fill=card["accent"])
                c.text(rx + 14, ry + 14, card["head"], size=13, bold=True, color="0F172A")
                by = ry + 40
                for b in card["bullets"]:
                    c.text(rx + 14, by, "*", size=11, bold=True, color=card["accent"])
                    by = c.wrapped(rx + 26, by, b, max_chars=40, size=10.5, leading=14, color="334155") + 6

        elif slide["kind"] == "pipeline":
            steps = slide["steps"]
            sy = 146
            sh = 56
            for i, (head, desc) in enumerate(steps):
                c.rect(48, sy, W - 96, sh, fill="FFFFFF", stroke="CBD5E1")
                c.rect(48, sy, 215, sh, fill="0F766E" if i % 2 == 0 else "1E293B")
                c.text(60, sy + 21, head, size=11.8, bold=True, color="FFFFFF")
                c.wrapped(276, sy + 13, desc, max_chars=90, size=11, leading=15, color="1E293B")
                sy += sh + 10

        elif slide["kind"] == "table":
            tbl = slide["table"]
            tx, ty, tw = 48, 146, W - 96
            row_h = 60
            c.rect(tx, ty, tw, 32, fill="0F172A")
            col_w = [235, 225, tw - 460]
            cx = tx
            for h_txt, w_col in zip(tbl["headers"], col_w):
                c.text(cx + 12, ty + 10, h_txt, size=11, bold=True, color="FFFFFF")
                cx += w_col
            for r_i, row in enumerate(tbl["rows"]):
                ry = ty + 32 + r_i * row_h
                c.rect(tx, ry, tw, row_h, fill="FFFFFF" if r_i % 2 == 0 else "F1F5F9", stroke="CBD5E1", lw=0.7)
                cx = tx
                for c_i, (cell, w_col) in enumerate(zip(row, col_w)):
                    c.wrapped(cx + 12, ry + 11, cell, max_chars=int(w_col / 6.3), size=10.5, leading=14, bold=(c_i == 0), color="0F172A" if c_i == 0 else "334155")
                    cx += w_col

        if "footer" in slide:
            c.rect(48, 470, W - 96, 30, fill="0F172A")
            c.text(62, 479, slide["footer"], size=10.5, bold=True, color="5EEAD4")

        # Slide footer bar
        c.text(48, 514, "Sol Aavanam | Scaler + Wispr Hackathon Submission", size=9, color="94A3B8" if is_hero else "64748B")
        c.text(W - 95, 514, f"Slide {idx} / {len(SLIDES)}", size=9, bold=True, color="94A3B8" if is_hero else "475569")
        pages.append(c)

    return compile_pdf(pages)


def render_brief_pdf() -> bytes:
    """2-page A4 evaluation handover PDF for hackathon judges."""
    W, H = 595.0, 842.0  # A4 portrait
    pages: list[PdfCanvas] = []

    # Page 1
    p1 = PdfCanvas(W, H)
    p1.rect(0, 0, W, H, fill="FFFFFF")
    p1.rect(0, 0, W, 88, fill="0F172A")
    p1.rect(0, 88, W, 4, fill="14B8A6")
    p1.text(36, 22, "SOL AAVANAM  --  HACKATHON EVALUATION BRIEF", size=17, bold=True, color="FFFFFF")
    p1.text(36, 48, "Speak in Tamil, Telugu, Hindi, or Kannada. Get a typed, print-ready document.", size=11, color="CBD5E1")
    p1.text(36, 65, "Scaler + Wispr Hackathon  |  Repository: github.com/Riyasyacub/sol_aavanam", size=9.5, color="5EEAD4")

    y = 108
    p1.text(36, y, "1. SUBMISSION CHECKLIST & EVALUATION LINKS", size=12, bold=True, color="0F766E")
    y += 20
    items = [
        ("01. GitHub Repository", "https://github.com/Riyasyacub/sol_aavanam (FastAPI + LangGraph + SQLite + Tests)"),
        ("02. Pitch Deck (PPTX / PDF)", "Sol_Aavanam_Pitch_Deck.pptx & Sol_Aavanam_Pitch_Deck.pdf (4x25% rubric aligned)"),
        ("03. Live Hub & Prototype", "https://riyasyacub.github.io/sol_aavanam/ (Interactive demo + live backend connector)"),
        ("04. Local Run (Docker)", "docker compose up --build  ->  http://localhost:8000 (works without API key for UI)"),
    ]
    for k, v in items:
        p1.rect(36, y, W - 72, 26, fill="F8FAFC", stroke="CBD5E1", lw=0.6)
        p1.text(44, y + 8, k, size=9.5, bold=True, color="0F172A")
        p1.text(192, y + 8, v, size=9.2, color="334155")
        y += 30

    y += 12
    p1.text(36, y, "2. JURY SCORING MATRIX COVERAGE (25% EACH)", size=12, bold=True, color="0F766E")
    y += 20
    pillars = [
        ("Problem & Market (25%)", "0F766E",
         "Outside register offices & police stations, getting a document takes 2 people (one dictates, one types). "
         "Target beachhead: regional typing centres, e-Sevai shops & advocates' clerks. Sarvam cost ~Rs. 3-5/doc vs Rs. 20-100+ typist fee."),
        ("Competitive Edge (25%)", "4F46E5",
         "Unlike raw voice typing (no format) or Rs. 1,899 online portals (English metro users), Sol Aavanam sells TO the typist. "
         "Shops paste existing formats -> AI extracts blanks without rewriting boilerplate -> public templates earn usage credits."),
        ("Technical Depth (25%)", "0F172A",
         "Browser PCM silence compression (~0.3s) + smart Sarvam quick/batch STT routing (saaras:v4) + LangGraph interrupt/resume "
         "follow-up questions (sarvam-105b) + anti-hallucination grounding (112/3 survey restore, virama-aware Check This flags) + OOXML .docx & bulbul:v3 TTS."),
        ("Risks & Mitigation (25%)", "B45309",
         "Draft-only legal posture pending Tamil lawyer review; Check This + source-sentence + Read Aloud audio review to catch role swaps; "
         "DPDP-ready zero-transcript DB + Sarvam training opt-out; per-IP rate limiter + daily INR spending cap."),
    ]
    for head, col, body in pillars:
        p1.rect(36, y, W - 72, 82, fill="FFFFFF", stroke="CBD5E1", lw=0.7)
        p1.rect(36, y, 5, 82, fill=col)
        p1.text(50, y + 10, head, size=10.5, bold=True, color=col)
        p1.wrapped(50, y + 28, body, max_chars=88, size=9.3, leading=13, color="334155")
        y += 90

    y += 8
    p1.text(36, y, "3. VERIFIED ENGINEERING INVENTORY", size=12, bold=True, color="0F766E")
    y += 18
    stats = [
        "Automated Tests: 86 Python tests (pytest) + 31 JavaScript unit tests (node --test) = 117/117 passing.",
        "Extraction Evals: 6-case eval suite testing colloquial Tanglish -> formal tone, IST dates & survey numbers.",
        "Zero-Build Frontend: Vanilla HTML/CSS/ES modules; dual English + Tamil/Telugu/Hindi/Kannada UI.",
    ]
    for st in stats:
        p1.text(44, y, f"* {st}", size=9.5, color="1E293B")
        y += 15

    p1.text(36, H - 28, "Sol Aavanam | Evaluation Brief", size=8.5, color="64748B")
    p1.text(W - 85, H - 28, "Page 1 / 2", size=8.5, bold=True, color="475569")
    pages.append(p1)

    # Page 2
    p2 = PdfCanvas(W, H)
    p2.rect(0, 0, W, H, fill="FFFFFF")
    p2.rect(0, 0, W, 42, fill="0F172A")
    p2.text(36, 14, "SOL AAVANAM  --  4-MINUTE LIVE DEMO SCRIPT & TECHNICAL ARCHITECTURE", size=11.5, bold=True, color="FFFFFF")

    y = 62
    p2.text(36, y, "4. RECOMMENDED 4-MINUTE ROUND 1 DEMO SCRIPT", size=12, bold=True, color="0F766E")
    y += 20
    demo_steps = [
        ("0:00 - 0:40 | Problem", "Explain the two-person registrar-office typing bottleneck and unit economics (Rs. 3-5 AI cost vs Rs. 20-100+ typist fee)."),
        ("0:40 - 1:30 | Speak Out of Order", "Select Tamil + House Rental Agreement. Dictate rent, advance, and parties -- intentionally omitting start_date & witnesses."),
        ("1:30 - 2:20 | LangGraph Follow-Up", "Show the stateful chat asking only for the missing start_date & term. Answer by voice ('next month 1st for 12 months')."),
        ("2:20 - 3:10 | Grounded Preview", "Show calculated end_date, Indian rupees in words, 'Check this' grounding badges, source sentences & Read Aloud (bulbul:v3)."),
        ("3:10 - 4:00 | Export & Typist Edge", "Show Print/PDF + .docx export + Paste-Your-Own-Format custom template + 12-week pilot roadmap."),
    ]
    for head, desc in demo_steps:
        p2.rect(36, y, W - 72, 44, fill="F8FAFC", stroke="CBD5E1", lw=0.6)
        p2.text(46, y + 8, head, size=9.8, bold=True, color="0F172A")
        p2.wrapped(46, y + 23, desc, max_chars=88, size=9.2, leading=12.5, color="334155")
        y += 50

    y += 14
    p2.text(36, y, "5. KEY MODULES IN REPOSITORY", size=12, bold=True, color="0F766E")
    y += 20
    modules = [
        ("app/flow.py & app/follow_up.py", "LangGraph StateGraph with InMemorySaver, interrupt/resume, grouped question planner, IST end-date math."),
        ("app/grounding.py", "Survey number restoration (112/3), Indic virama-aware Check This flags, source-sentence attribution."),
        ("app/extraction.py & correction.py", "Sarvam-105B JSON schema extraction, formal persona rewriting, digit-preserving grammar diff."),
        ("app/sarvam.py & sarvam_batch.py", "Smart <=29s quick STT vs >29s batch job orchestration with exponential backoff polling."),
        ("app/templates_api.py & typists_api.py", "Custom template blank detection (no text rewrite) + SQLite scrypt auth & usage-credit ledger."),
        ("app/docx_export.py & tts.py", "Pure-Python OOXML .docx builder + Sarvam bulbul:v3 chunked audio read-aloud."),
        ("app/safety.py", "Per-IP rate limiter, daily INR spending cap & optional X-Access-Code middleware."),
    ]
    for mod, desc in modules:
        p2.rect(36, y, W - 72, 42, fill="FFFFFF", stroke="E2E8F0", lw=0.6)
        p2.text(44, y + 7, mod, size=9.3, bold=True, color="4F46E5")
        p2.wrapped(44, y + 20, desc, max_chars=98, size=8.8, leading=11.5, color="334155")
        y += 46

    p2.text(36, H - 28, "Sol Aavanam | Evaluation Brief", size=8.5, color="64748B")
    p2.text(W - 85, H - 28, "Page 2 / 2", size=8.5, bold=True, color="475569")
    pages.append(p2)

    return compile_pdf(pages)


# ---------------------------------------------------------------------------
# Pure-Python 16:9 OOXML .pptx Generator
# ---------------------------------------------------------------------------

_CONTENT_TYPES_PPTX = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-officedocument.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/>
  <Override PartName="/ppt/slideMasters/slideMaster1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideMaster+xml"/>
  <Override PartName="/ppt/slideLayouts/slideLayout1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideLayout+xml"/>
  <Override PartName="/ppt/theme/theme1.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/>
  {overrides}
</Types>"""

_ROOT_RELS_PPTX = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="ppt/presentation.xml"/>
</Relationships>"""

_THEME_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<a:theme xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" name="SolAavanam">
  <a:themeElements>
    <a:clrScheme name="SolAavanam">
      <a:dk1><a:srgbClr val="0F172A"/></a:dk1>
      <a:lt1><a:srgbClr val="FFFFFF"/></a:lt1>
      <a:dk2><a:srgbClr val="1E293B"/></a:dk2>
      <a:lt2><a:srgbClr val="F8FAFC"/></a:lt2>
      <a:accent1><a:srgbClr val="0F766E"/></a:accent1>
      <a:accent2><a:srgbClr val="4F46E5"/></a:accent2>
      <a:accent3><a:srgbClr val="B45309"/></a:accent3>
      <a:accent4><a:srgbClr val="14B8A6"/></a:accent4>
      <a:accent5><a:srgbClr val="334155"/></a:accent5>
      <a:accent6><a:srgbClr val="64748B"/></a:accent6>
      <a:hlink><a:srgbClr val="0F766E"/></a:hlink>
      <a:folHlink><a:srgbClr val="4F46E5"/></a:folHlink>
    </a:clrScheme>
    <a:fontScheme name="SolAavanam">
      <a:majorFont><a:latin typeface="Calibri"/><a:ea typeface=""/><a:cs typeface=""/></a:majorFont>
      <a:minorFont><a:latin typeface="Calibri"/><a:ea typeface=""/><a:cs typeface=""/></a:minorFont>
    </a:fontScheme>
    <a:fmtScheme name="SolAavanam">
      <a:fillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:fillStyleLst>
      <a:lnStyleLst><a:ln w="9525"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln><a:ln w="19050"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln><a:ln w="25400"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln></a:lnStyleLst>
      <a:effectStyleLst><a:effectStyle><a:effectLst/></a:effectStyle><a:effectStyle><a:effectLst/></a:effectStyle><a:effectStyle><a:effectLst/></a:effectStyle></a:effectStyleLst>
      <a:bgFillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:bgFillStyleLst>
    </a:fmtScheme>
  </a:themeElements>
</a:theme>"""

_SLIDE_MASTER_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:sldMaster xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">
  <p:cSld><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr/></p:spTree></p:cSld>
  <p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6"/>
  <p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst>
</p:sldMaster>"""

_SLIDE_MASTER_RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" Target="../slideLayouts/slideLayout1.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme" Target="../theme/theme1.xml"/>
</Relationships>"""

_SLIDE_LAYOUT_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:sldLayout xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" type="blank" preserve="1">
  <p:cSld name="Blank"><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr/></p:spTree></p:cSld>
</p:sldLayout>"""

_SLIDE_LAYOUT_RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster" Target="../slideMasters/slideMaster1.xml"/>
</Relationships>"""

PT_TO_EMU = 12700  # 1 pt = 12700 EMU; 960pt = 12192000 (13.333 in), 540pt = 6858000 (7.5 in)


def _emu(pt: float) -> int:
    return int(round(pt * PT_TO_EMU))


def _shape_box(
    shape_id: int,
    x_pt: float,
    y_pt: float,
    w_pt: float,
    h_pt: float,
    *,
    fill: str | None = None,
    line: str | None = None,
    paragraphs: list[tuple[str, int, bool, str]] | None = None,
) -> str:
    fill_xml = f'<a:solidFill><a:srgbClr val="{fill}"/></a:solidFill>' if fill else "<a:noFill/>"
    line_xml = f'<a:ln w="9525"><a:solidFill><a:srgbClr val="{line}"/></a:solidFill></a:ln>' if line else '<a:ln><a:noFill/></a:ln>'
    p_xml = ""
    if paragraphs:
        chunks = []
        for text, sz_pt, bold, color in paragraphs:
            b_attr = ' b="1"' if bold else ""
            chunks.append(
                f'<a:p><a:pPr marL="0" indent="0" algn="l"><a:spcAft><a:spcPts val="400"/></a:spcAft></a:pPr>'
                f'<a:r><a:rPr lang="en-US" sz="{sz_pt * 100}"{b_attr} dirty="0">'
                f'<a:solidFill><a:srgbClr val="{color}"/></a:solidFill>'
                f'<a:latin typeface="Calibri"/><a:cs typeface="Calibri"/>'
                f'</a:rPr><a:t>{escape(text)}</a:t></a:r></a:p>'
            )
        p_xml = "".join(chunks)
    else:
        p_xml = "<a:p><a:endParaRPr lang=\"en-US\"/></a:p>"

    return (
        f'<p:sp><p:nvSpPr><p:cNvPr id="{shape_id}" name="Shape {shape_id}"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>'
        f'<p:spPr><a:xfrm><a:off x="{_emu(x_pt)}" y="{_emu(y_pt)}"/><a:ext cx="{_emu(w_pt)}" cy="{_emu(h_pt)}"/></a:xfrm>'
        f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>{fill_xml}{line_xml}</p:spPr>'
        f'<p:txBody><a:bodyPr wrap="square" lIns="76200" tIns="50800" rIns="76200" bIns="50800" anchor="t"/><a:lstStyle/>{p_xml}</p:txBody></p:sp>'
    )


def _table_shape(shape_id: int, x_pt: float, y_pt: float, col_widths_pt: list[float], headers: list[str], rows: list[list[str]], row_h_pt: float = 42) -> str:
    total_w = sum(col_widths_pt)
    total_h = 30 + row_h_pt * len(rows)
    grid_cols = "".join(f'<a:gridCol w="{_emu(w)}"/>' for w in col_widths_pt)

    def cell_xml(txt: str, fill: str, sz: int, bold: bool, color: str) -> str:
        b_attr = ' b="1"' if bold else ""
        return (
            f'<a:tc><a:txBody><a:bodyPr wrap="square" lIns="60000" tIns="40000" rIns="60000" bIns="40000"/>'
            f'<a:lstStyle/><a:p><a:r><a:rPr lang="en-US" sz="{sz * 100}"{b_attr}>'
            f'<a:solidFill><a:srgbClr val="{color}"/></a:solidFill></a:rPr><a:t>{escape(txt)}</a:t></a:r></a:p></a:txBody>'
            f'<a:tcPr><a:solidFill><a:srgbClr val="{fill}"/></a:solidFill></a:tcPr></a:tc>'
        )

    tr_xml = [f'<a:tr h="{_emu(30)}">' + "".join(cell_xml(h, "0F172A", 10, True, "FFFFFF") for h in headers) + "</a:tr>"]
    for r_i, row in enumerate(rows):
        bg = "FFFFFF" if r_i % 2 == 0 else "F1F5F9"
        cells = "".join(cell_xml(c, bg, 10, i == 0, "0F172A" if i == 0 else "334155") for i, c in enumerate(row))
        tr_xml.append(f'<a:tr h="{_emu(row_h_pt)}">{cells}</a:tr>')

    return (
        f'<p:graphicFrame><p:nvGraphicFramePr><p:cNvPr id="{shape_id}" name="Table {shape_id}"/><p:cNvGraphicFramePr><a:graphicFrameLocks noGrp="1"/></p:cNvGraphicFramePr><p:nvPr/></p:nvGraphicFramePr>'
        f'<p:xfrm><a:off x="{_emu(x_pt)}" y="{_emu(y_pt)}"/><a:ext cx="{_emu(total_w)}" cy="{_emu(total_h)}"/></p:xfrm>'
        f'<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/table">'
        f'<a:tbl><a:tblPr firstRow="1" bandRow="1"/><a:tblGrid>{grid_cols}</a:tblGrid>{"".join(tr_xml)}</a:tbl>'
        f'</a:graphicData></a:graphic></p:graphicFrame>'
    )


def _slide_xml(slide: dict, idx: int, total: int) -> str:
    W, H = 960.0, 540.0
    is_hero = slide["kind"] == "hero"
    shapes: list[str] = []
    sid = 2

    # Background + top bar
    shapes.append(_shape_box(sid, 0, 0, W, H, fill="0F172A" if is_hero else "F8FAFC")); sid += 1
    shapes.append(_shape_box(sid, 0, 0, W, 6, fill="14B8A6")); sid += 1

    # Badge + title + subtitle
    shapes.append(_shape_box(sid, 48, 26, 480, 24, fill="1E293B" if is_hero else "E2E8F0",
                             paragraphs=[(slide["badge"], 10, True, "5EEAD4" if is_hero else "0F766E")])); sid += 1
    title_text = "Sol Aavanam (சொல் ஆவணம்)" if is_hero else slide["title"]
    shapes.append(_shape_box(sid, 44, 56, W - 88, 42,
                             paragraphs=[(title_text, 32 if is_hero else 23, True, "FFFFFF" if is_hero else "0F172A")])); sid += 1
    shapes.append(_shape_box(sid, 44, 98, W - 88, 38,
                             paragraphs=[(slide["subtitle"], 15 if is_hero else 12, False, "CBD5E1" if is_hero else "475569")])); sid += 1

    if slide["kind"] == "hero":
        box_w, box_h = 418, 122
        for i, (head, desc) in enumerate(slide["highlights"]):
            bx = 48 + (i % 2) * (box_w + 28)
            by = 178 + (i // 2) * (box_h + 22)
            shapes.append(_shape_box(sid, bx, by, box_w, box_h, fill="1E293B", line="334155")); sid += 1
            shapes.append(_shape_box(sid, bx, by, 6, box_h, fill="14B8A6")); sid += 1
            shapes.append(_shape_box(sid, bx + 16, by + 14, box_w - 28, box_h - 24,
                                     paragraphs=[(head, 15, True, "5EEAD4"), (desc, 12, False, "E2E8F0")])); sid += 1

    elif slide["kind"] == "cards":
        cards = slide["cards"]
        gap = 20
        cw = (W - 96 - gap * (len(cards) - 1)) / len(cards)
        for i, card in enumerate(cards):
            cx = 48 + i * (cw + gap)
            shapes.append(_shape_box(sid, cx, 148, cw, 308, fill="FFFFFF", line="CBD5E1")); sid += 1
            shapes.append(_shape_box(sid, cx, 148, cw, 6, fill=card["accent"])); sid += 1
            paras = [(card["head"], 14, True, "0F172A")] + [(f"• {b}", 11, False, "334155") for b in card["bullets"]]
            shapes.append(_shape_box(sid, cx + 10, 162, cw - 20, 286, paragraphs=paras)); sid += 1

    elif slide["kind"] == "table_and_cards":
        tbl = slide["table"]
        shapes.append(_table_shape(sid, 48, 142, [140, 185, 215], tbl["headers"], tbl["rows"], row_h_pt=48)); sid += 1
        rx = 604
        rw = W - 48 - rx
        for c_i, card in enumerate(slide["cards"]):
            ry = 142 + c_i * 158
            shapes.append(_shape_box(sid, rx, ry, rw, 144, fill="FFFFFF", line="CBD5E1")); sid += 1
            shapes.append(_shape_box(sid, rx, ry, rw, 5, fill=card["accent"])); sid += 1
            paras = [(card["head"], 13, True, "0F172A")] + [(f"• {b}", 11, False, "334155") for b in card["bullets"]]
            shapes.append(_shape_box(sid, rx + 8, ry + 10, rw - 16, 128, paragraphs=paras)); sid += 1

    elif slide["kind"] == "pipeline":
        sy = 144
        for i, (head, desc) in enumerate(slide["steps"]):
            shapes.append(_shape_box(sid, 48, sy, W - 96, 56, fill="FFFFFF", line="CBD5E1")); sid += 1
            shapes.append(_shape_box(sid, 48, sy, 215, 56, fill="0F766E" if i % 2 == 0 else "1E293B",
                                     paragraphs=[(head, 11, True, "FFFFFF")])); sid += 1
            shapes.append(_shape_box(sid, 270, sy + 4, W - 326, 48, paragraphs=[(desc, 11, False, "1E293B")])); sid += 1
            sy += 65

    elif slide["kind"] == "table":
        tbl = slide["table"]
        shapes.append(_table_shape(sid, 48, 146, [230, 220, W - 546], tbl["headers"], tbl["rows"], row_h_pt=58)); sid += 1

    if "footer" in slide:
        shapes.append(_shape_box(sid, 48, 468, W - 96, 32, fill="0F172A",
                                 paragraphs=[(slide["footer"], 10, True, "5EEAD4")])); sid += 1

    shapes.append(_shape_box(sid, 44, 506, 500, 24, paragraphs=[("Sol Aavanam | Scaler + Wispr Hackathon Submission", 9, False, "94A3B8" if is_hero else "64748B")])); sid += 1
    shapes.append(_shape_box(sid, W - 120, 506, 80, 24, paragraphs=[(f"Slide {idx} / {total}", 9, True, "94A3B8" if is_hero else "475569")])); sid += 1

    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<p:sld xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
        'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">'
        '<p:cSld><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
        '<p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>'
        f'{"".join(shapes)}</p:spTree></p:cSld></p:sld>'
    )


def _notes_xml(notes_text: str) -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<p:notes xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
        'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">'
        '<p:cSld><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr/>'
        '<p:sp><p:nvSpPr><p:cNvPr id="2" name="Notes"/><p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr><p:nvPr><p:ph type="body" idx="1"/></p:nvPr></p:nvSpPr>'
        '<p:spPr/><p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:r><a:rPr lang="en-US"/><a:t>'
        f'{escape(notes_text)}'
        '</a:t></a:r></a:p></p:txBody></p:sp></p:spTree></p:cSld></p:notes>'
    )


def build_pptx(out_path: Path) -> None:
    total = len(SLIDES)
    overrides = []
    sld_id_list = []
    pres_rels = [
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster" Target="slideMasters/slideMaster1.xml"/>'
    ]
    for i in range(1, total + 1):
        overrides.append(f'<Override PartName="/ppt/slides/slide{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>')
        overrides.append(f'<Override PartName="/ppt/notesSlides/notesSlide{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.notesSlide+xml"/>')
        rid = f"rId{i + 1}"
        sld_id_list.append(f'<p:sldId id="{255 + i}" r:id="{rid}"/>')
        pres_rels.append(f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slides/slide{i}.xml"/>')

    pres_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<p:presentation xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
        'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" saveSubsetFonts="1">'
        '<p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst>'
        f'<p:sldIdLst>{"".join(sld_id_list)}</p:sldIdLst>'
        '<p:sldSz cx="12192000" cy="6858000" type="screen16x9"/>'
        '<p:notesSz cx="6858000" cy="9144000"/>'
        '</p:presentation>'
    )
    pres_rels_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        f'{"".join(pres_rels)}</Relationships>'
    )

    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", _CONTENT_TYPES_PPTX.format(overrides="\n  ".join(overrides)))
        zf.writestr("_rels/.rels", _ROOT_RELS_PPTX)
        zf.writestr("ppt/presentation.xml", pres_xml)
        zf.writestr("ppt/_rels/presentation.xml.rels", pres_rels_xml)
        zf.writestr("ppt/theme/theme1.xml", _THEME_XML)
        zf.writestr("ppt/slideMasters/slideMaster1.xml", _SLIDE_MASTER_XML)
        zf.writestr("ppt/slideMasters/_rels/slideMaster1.xml.rels", _SLIDE_MASTER_RELS)
        zf.writestr("ppt/slideLayouts/slideLayout1.xml", _SLIDE_LAYOUT_XML)
        zf.writestr("ppt/slideLayouts/_rels/slideLayout1.xml.rels", _SLIDE_LAYOUT_RELS)

        for i, slide in enumerate(SLIDES, start=1):
            zf.writestr(f"ppt/slides/slide{i}.xml", _slide_xml(slide, i, total))
            zf.writestr(
                f"ppt/slides/_rels/slide{i}.xml.rels",
                '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" Target="../slideLayouts/slideLayout1.xml"/>'
                f'<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/notesSlide" Target="../notesSlides/notesSlide{i}.xml"/>'
                '</Relationships>',
            )
            zf.writestr(f"ppt/notesSlides/notesSlide{i}.xml", _notes_xml(slide["notes"]))
            zf.writestr(
                f"ppt/notesSlides/_rels/notesSlide{i}.xml.rels",
                '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                f'<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="../slides/slide{i}.xml"/>'
                '</Relationships>',
            )


def main() -> None:
    SUBMISSION_DIR.mkdir(parents=True, exist_ok=True)
    DOCS_ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    deck_pdf = SUBMISSION_DIR / "Sol_Aavanam_Pitch_Deck.pdf"
    brief_pdf = SUBMISSION_DIR / "Sol_Aavanam_Evaluation_Brief.pdf"
    deck_pptx = SUBMISSION_DIR / "Sol_Aavanam_Pitch_Deck.pptx"

    deck_pdf.write_bytes(render_deck_pdf())
    brief_pdf.write_bytes(render_brief_pdf())
    build_pptx(deck_pptx)

    for src in (deck_pdf, brief_pdf, deck_pptx):
        shutil.copy2(src, DOCS_ASSETS_DIR / src.name)
        print(f"Generated {src.relative_to(ROOT)} ({src.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
