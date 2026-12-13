"""Generate hackathon evaluation artifacts styled after the VC Pitch Deck reference:
1. submission/Sol_Aavanam_Pitch_Deck.pptx (10-slide 16:9 PowerPoint with speaker notes)
2. submission/Sol_Aavanam_Pitch_Deck.pdf  (10-slide 16:9 vector PDF matching the VC theme)
3. submission/Sol_Aavanam_Evaluation_Brief.pdf (A4 2-page judge handover PDF)

Also copies deliverables into docs/assets/ for GitHub Pages download.
Accurately reflects the live architecture: client-driven multi-turn extraction via
POST /api/documents/{id}/extract (with `only` missing fields) in documents.js + followup.js,
and the backend LangGraph StateGraph (/session & /answer) in app/flow.py.
"""
from __future__ import annotations

import math
import shutil
import struct
import zlib
from pathlib import Path
from xml.sax.saxutils import escape
import zipfile

ROOT = Path(__file__).resolve().parent.parent
SUBMISSION_DIR = ROOT / "submission"
DOCS_ASSETS_DIR = ROOT / "docs" / "assets"
FONT_DIR = ROOT / "scripts" / "fonts"

# VC Pitch Deck Palette (inspired by Zacht Studios reference)
BG_ICE = "F4F5FE"
BG_WHITE = "FFFFFF"
INK_NAVY = "0F1442"
INK_SLATE = "474D70"
VIOLET = "6E63F5"
VIOLET_LIGHT = "8A80FF"
VIOLET_SOFT = "E4E2FC"
VIOLET_MIST = "ECEBFF"
BORDER_SOFT = "D8DAF0"
TEAL_ACCENT = "0F766E"
AMBER_ACCENT = "B45309"


SLIDES = [
    {
        "kind": "hero_split",
        "top_left": "SCALER + WISPR HACKATHON",
        "top_right": "SOL AAVANAM · EVALUATION DECK",
        "kicker": "DECEMBER 2026 · TAMIL · TELUGU · HINDI · KANNADA",
        "title": "SOL AAVANAM\nPITCH DECK",
        "subtitle": "Speak in your own language. Get a typed, print-ready legal or civic document.",
        "mockup_title": "Rental Agreement (Tamil)",
        "mockup_items": [
            ("1. Voice Input", "Monthly rent 8000, advance 30000, Gandhi St..."),
            ("2. Live Checklist & Turn 2", "User sees missing dates/witnesses & speaks 2nd turn"),
            ("3. Computed & Grounded", "end_date: 30-11-2027 | Rs. 8,000 in words"),
            ("4. Export Ready", "Check This flags + A4 PDF + OOXML .docx"),
        ],
        "notes": (
            "Slide 1 (15s): Introduce Sol Aavanam -- voice-first regional document drafting in Tamil, Telugu, "
            "Hindi, and Kannada for typing centres, e-Sevai shops, and citizens."
        ),
    },
    {
        "kind": "mission_violet",
        "kicker": "MISSION STATEMENT",
        "statement": (
            "Turn every regional typing shop and smartphone voice note into a fast, "
            "grounded, print-ready legal document -- without needing to type complex scripts."
        ),
        "sub": "Built for the 90%+ who speak regional languages fluently but rely on two-person dictation outside registrar offices.",
        "notes": (
            "Slide 2 (15s): State the mission simply. Outside register offices, taluk offices, and police stations, "
            "one person dictates while another types. We collapse that two-person bottleneck into one voice-first workflow."
        ),
    },
    {
        "kind": "overview_chart",
        "kicker": "OVERVIEW / AT A GLANCE",
        "title": "High-margin regional document drafting -- built and verified.",
        "highlights": [
            ("Product & Languages", "5 built-in legal/civic formats + custom shop templates across Tamil, Telugu, Hindi & Kannada."),
            ("Target Customers", "B2B2C beachhead: regional typing centres, e-Sevai / CSC operators & advocates' clerks."),
            ("Engineering Proof", "86 pytest + 31 Node.js tests (117/117 passing) + 6/6 offline extraction & tone evals."),
        ],
        "chart_title": "ILLUSTRATIVE MONTHLY REVENUE (RS. THOUSANDS / AT RS. 20/DOC)",
        "bars": [
            ("1 Shop", 5, "5K"),
            ("5 Pilot", 25, "25K"),
            ("10 Shops", 50, "50K"),
            ("20 Shops", 100, "100K"),
            ("50 Shops", 250, "250K"),
        ],
        "notes": (
            "Slide 3 (25s): Summarize traction & unit economics. At 10 docs/day x 25 days @ Rs. 20/doc, one shop generates "
            "Rs. 5,000/month (~Rs. 3-5 Sarvam AI cost/doc). Twenty shops = Rs. 1 Lakh/month recurring."
        ),
    },
    {
        "kind": "split_50_50",
        "left_kicker": "25% RUBRIC · THE PROBLEM",
        "left_q": "Why is getting a regional document drafted still a slow two-person queue?",
        "left_points": [
            "Citizens speak Tamil/Hindi/Telugu/Kannada fluently, but regional keyboards are hard.",
            "Phone voice typing outputs messy prose with no legal structure or blanks.",
            "Online portals (Rs. 1,899+GST) serve English-literate metro users, not local shops.",
        ],
        "right_kicker": "WHY NOW?",
        "right_q": "Indic voice + LLM costs just dropped to ~Rs. 3-5 per document.",
        "right_points": [
            "Sarvam saaras:v4 STT (Rs. 0.49/min) + sarvam-105b handle colloquial speech & Tanglish.",
            "At Rs. 20-100+ typist fees, shops get 3x throughput and immediate margin.",
            "Selling TO typing centres gives us built-in walk-in demand and printers on day one.",
        ],
        "notes": (
            "Slide 4 (35s): Cover Problem & Why Now (25% rubric). Focus on the real register-office friction and why "
            "modern Indian-language voice AI finally makes unit economics work."
        ),
    },
    {
        "kind": "market_circles",
        "kicker": "25% RUBRIC · MARKET OPPORTUNITY",
        "title": "From Tamil Nadu typing centres to pan-India civic & legal drafting.",
        "tiers": [
            ("Total Addressable Market (TAM)", "Hundreds of millions of Indian citizens & businesses needing regional rental, police, petition & property drafts."),
            ("Serviceable Addressable Market (SAM)", "Thousands of regional typing centres, e-Sevai / CSC kiosks & advocate clerk desks across TN, AP/TS, KA & Hindi states."),
            ("Target Beachhead", "Tamil Nadu register-office & taluk typing shops (5 free pilot shops -> 20-50 paid shops)."),
            ("Unit Margin", "Rs. 3-5 Sarvam cost/doc vs Rs. 20-49 app pack or Rs. 20-100+ shop fee."),
        ],
        "circles": [
            ("TAM", "All Regional Docs", "C5C0FA"),
            ("SAM", "Typing & CSC Shops", "A29BFE"),
            ("TARGET", "TN Pilot Shops", "7C72FF"),
            ("UNIT", "Rs.3-5 Cost", "584CE8"),
        ],
        "notes": (
            "Slide 5 (30s): Walk through TAM -> SAM -> Target Beachhead -> Unit Margin. "
            "Show disciplined focus: launch Tamil-first in typing shops before scaling multi-state."
        ),
    },
    {
        "kind": "solution_3col",
        "kicker": "SOLUTION · CORE CAPABILITIES",
        "title": "Three pillars turn spoken speech into verified, print-ready documents.",
        "cols": [
            ("01 · Multi-Turn Voice Intake", "ECEBFF",
             "Speak out of order in Tamil, Telugu, Hindi or Kannada. Live extracted chips + 'What to mention' checklist show what's filled; add extra voice turns anytime."),
            ("02 · Zero-Invented Boilerplate", "E4E2FC",
             "Fixed legal clauses stay locked in templates. Colloquial speech is rewritten to formal official tone; survey numbers like 112/3 are restored & flagged."),
            ("03 · Print, Word & Audio QA", "D8D4FA",
             "Live A4 PDF print, Indian lakhs/crores in words, pure-Python OOXML .docx export, and Sarvam bulbul:v3 Read Aloud audio review."),
        ],
        "notes": (
            "Slide 6 (30s): Explain the 3 product capabilities that directly solve messy speech, legal clause safety, "
            "and verification for users who struggle to read dense text."
        ),
    },
    {
        "kind": "tech_split",
        "kicker": "25% RUBRIC · TECHNICAL DEPTH",
        "title": "Purpose-built voice, grounding & safety stack -- not a thin LLM wrapper.",
        "bullets": [
            ("Browser Audio Engineering", "PCM Worklet compresses silences to ~0.3s so natural pauses don't split sentences (10m main / 2m field mic)."),
            ("Smart Sarvam Routing", "saaras:v4 quick STT (<=29s) or automatic batch job polling (>29s) + registrar vocabulary hints + digit-safe grammar diff."),
            ("Multi-Turn Extraction Flow", "Live UI (documents.js + followup.js) displays extracted chips & 'What to mention' progress; user-initiated extra turns call POST /api/documents/{id}/extract with `only` blank fields without overwriting existing values."),
            ("Grounding & Safety Guardrails", "Indic virama-aware 'Check this' flags, source-sentence chips, computed rental end_date, per-IP rate limit, daily INR spend cap & access code."),
        ],
        "panel_title": "Verified Engineering Stack",
        "panel_rows": [
            ("Backend", "FastAPI + SQLite (scrypt) + OOXML .docx"),
            ("AI Models", "saaras:v4 · sarvam-105b · bulbul:v3"),
            ("Frontend", "Zero-build vanilla JavaScript"),
            ("Tests & Evals", "86 pytest + 31 Node + 6/6 offline evals"),
        ],
        "notes": (
            "Slide 7 (45s): Deep dive on technical depth (25% rubric). Explain accurately that the live UI shows "
            "extracted chips + 'What to mention' checklist and lets the user speak additional turns via stateless /extract "
            "with `only` blank fields (no bot-asked follow-up questions in the UI)."
        ),
    },
    {
        "kind": "edge_business",
        "kicker": "25% RUBRIC · COMPETITIVE EDGE & REVENUE",
        "title": "How we win adoption & monetize typing centres.",
        "table_headers": ["Alternative", "Limitation", "Sol Aavanam Edge"],
        "table_rows": [
            ["Human Typist", "Manual typing bottleneck", "3x faster drafting; keeps walk-in footfall"],
            ["Phone Voice Typing", "No legal format or blanks", "Fixed clauses + formal tone + fields"],
            ["PleadEasy (Rs.499/mo)", "Advocate court pleadings", "Everyday shop docs + 4 languages"],
            ["IndiaFilings / TNREGINET", "Rs.1,899+ / deeds only", "Rs.20-49 drafts; complaints & shop formats"],
        ],
        "plans": [
            ("Operator Packs", "Rs. 499 / 25 docs", "Primary GTM wedge for typing shops"),
            ("Pay-Per-Doc / SaaS", "Rs. 49 or Rs. 999/mo", "Walk-in citizen & high-volume shop tiers"),
            ("Template Flywheel", "Private / Public Credits", "Paste shop doc -> extract blanks -> earn credits"),
        ],
        "notes": (
            "Slide 8 (35s): Cover Competitive Edge & Business Model (25% rubric). Highlight Paste-Your-Own-Format "
            "custom templates (no boilerplate rewrite) and the SQLite credit ledger in app/typists_api.py."
        ),
    },
    {
        "kind": "risks_table",
        "kicker": "25% RUBRIC · RISKS & LIMITATIONS",
        "title": "Transparent limitations with concrete architectural & pilot controls.",
        "headers": ["Risk / Limitation", "Why It Matters", "Current Control & Next Step"],
        "rows": [
            ["AI role swaps & noisy shops", "Owner/tenant swapped in early test; WER unmeasured", "'Check this' flags, source sentences, Read Aloud TTS & 50-100 audio eval set"],
            ["Citizen PII (DPDP 2027)", "Names/complaints sent to STT/LLM", "Sarvam training opt-out, zero transcript DB, consent & clear-draft controls"],
            ["Single vendor & API drain", "Credit abuse on public demo links", "Per-IP rate limit + daily INR spend cap + access code; modular clients"],
            ["Desktop-first POC UX", "Walk-in citizens often arrive on mobile phones", "Launch on typing-shop desktops first; responsive mobile recording in Phase 2"],
        ],
        "notes": (
            "Slide 9 (30s): Address technical, privacy, and adoption risks honestly, paired with "
            "engineered controls (Check This flags, Read Aloud, rate limit, daily INR spend cap)."
        ),
    },
    {
        "kind": "roadmap_kpis",
        "kicker": "LIVE DEMO & 12-WEEK ROADMAP",
        "title": "4-minute live demo flow & validation milestones.",
        "kpis": [
            ("86 + 31", "Automated Python & JS Tests"),
            ("6 / 6", "Offline Extraction Evals"),
            ("~Rs. 3-5", "Sarvam Cost per Document"),
            ("5 Shops", "Weeks 6-9 Pilot Target"),
        ],
        "phases": [
            ("Weeks 1-2 · Field Discovery", "Visit 10-15 typing centres; collect 5 real shop formats & pricing."),
            ("Weeks 2-5 · Audio Accuracy Eval", "Benchmark 50-100 noisy shop recordings (>=95% name/number accuracy) & refine UI."),
            ("Weeks 6-9 · Free Shop Pilot", "Deploy in 5 shops; target >=3 weekly active shops & track docs printed/week."),
            ("Weeks 10-12 · Paid Launch", "Convert to Rs. 499/25-doc packs & scale custom template sharing."),
        ],
        "footer": "Repo: github.com/Riyasyacub/sol_aavanam   |   Hub: riyasyacub.github.io/sol_aavanam/   |   Local: docker compose up --build",
        "notes": (
            "Slide 10 (20s): Close with verified KPIs, the 12-week validation roadmap, and links before switching to the live demo."
        ),
    },
]


# ---------------------------------------------------------------------------
# Pure-Python PDF 1.4 Vector Generator (supports rounded-feel visuals, circles, bars)
# ---------------------------------------------------------------------------

class _Font:
    """A TrueType file, with what a PDF needs to embed it (ASCII 32-126 only)."""

    def __init__(self, filename: str, name: str, stem_v: int):
        self.name, self.stem_v = name, stem_v
        self.data = data = (FONT_DIR / filename).read_bytes()

        def u16(at: int) -> int:
            return struct.unpack_from(">H", data, at)[0]

        def s16(at: int) -> int:
            return struct.unpack_from(">h", data, at)[0]

        tables = {}
        for i in range(u16(4)):
            tag, _, offset, _ = struct.unpack_from(">4sIII", data, 12 + 16 * i)
            tables[tag] = offset
        head, hhea, hmtx, cmap = (tables[t] for t in (b"head", b"hhea", b"hmtx", b"cmap"))
        scale = 1000 / u16(head + 18)
        self.bbox = [round(s16(head + 36 + 2 * i) * scale) for i in range(4)]
        self.ascent = round(s16(hhea + 4) * scale)
        self.descent = round(s16(hhea + 6) * scale)

        for i in range(u16(cmap + 2)):
            platform, encoding, offset = struct.unpack_from(">HHI", data, cmap + 4 + 8 * i)
            if (platform, encoding) == (3, 1):
                sub = cmap + offset
                break
        else:
            raise ValueError(f"{filename}: no Windows Unicode character map")
        seg_bytes = u16(sub + 6)
        ends, starts = sub + 14, sub + 16 + seg_bytes
        deltas, ranges = starts + seg_bytes, starts + 2 * seg_bytes

        def glyph(code: int) -> int:
            for i in range(0, seg_bytes, 2):
                if u16(ends + i) >= code:
                    start = u16(starts + i)
                    if code < start:
                        return 0
                    jump = u16(ranges + i)
                    if not jump:
                        return (code + u16(deltas + i)) & 0xFFFF
                    found = u16(ranges + i + jump + 2 * (code - start))
                    return (found + u16(deltas + i)) & 0xFFFF if found else 0
            return 0

        metrics = u16(hhea + 34)
        self.widths = {
            code: round(u16(hmtx + 4 * min(glyph(code), metrics - 1)) * scale)
            for code in range(32, 127)
        }


BODY_FONT = _Font("Poppins-Regular.ttf", "Poppins-Regular", 80)
HEADING_FONT = _Font("PlusJakartaSans-Bold.ttf", "PlusJakartaSans-Bold", 140)


def _ascii(text: str) -> str:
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
        "\u00b7": "|",
    }
    for src, dst in replacements.items():
        text = text.replace(src, dst)
    return "".join(ch if 32 <= ord(ch) <= 126 else " " for ch in text)


def _pdf_safe(text: str) -> str:
    return _ascii(text).replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def text_width(text: str, size: float, bold: bool = False) -> float:
    font = HEADING_FONT if bold else BODY_FONT
    return sum(font.widths[ord(ch)] for ch in _ascii(text)) * size / 1000


def _wrap_text(text: str, max_width: float, size: float, bold: bool = False) -> list[str]:
    lines: list[str] = []
    for para in text.split("\n"):
        words = para.split()
        cur = ""
        for w in words:
            candidate = f"{cur} {w}".strip()
            if text_width(candidate, size, bold) <= max_width:
                cur = candidate
            else:
                if cur:
                    lines.append(cur)
                cur = w
        if cur:
            lines.append(cur)
        elif not words:
            lines.append("")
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
        parts.append("B" if (fill and stroke) else ("f" if fill else "S"))
        parts.append("Q")
        self.ops.append(" ".join(parts))

    def circle(self, cx: float, cy_top: float, radius: float, fill: str):
        cy = self.h - cy_top
        k = 0.5522847498 * radius
        r, g, b = _hex_rgb(fill)
        ops = [
            "q",
            f"{r:.3f} {g:.3f} {b:.3f} rg",
            f"{cx + radius:.2f} {cy:.2f} m",
            f"{cx + radius:.2f} {cy + k:.2f} {cx + k:.2f} {cy + radius:.2f} {cx:.2f} {cy + radius:.2f} c",
            f"{cx - k:.2f} {cy + radius:.2f} {cx - radius:.2f} {cy + k:.2f} {cx - radius:.2f} {cy:.2f} c",
            f"{cx - radius:.2f} {cy - k:.2f} {cx - k:.2f} {cy - radius:.2f} {cx:.2f} {cy - radius:.2f} c",
            f"{cx + k:.2f} {cy - radius:.2f} {cx + radius:.2f} {cy - k:.2f} {cx + radius:.2f} {cy:.2f} c",
            "f",
            "Q",
        ]
        self.ops.append(" ".join(ops))

    def text(self, x: float, y_top: float, s: str, size: float = 12, bold: bool = False, color: str = INK_NAVY):
        y = self.h - y_top - size * 0.85
        r, g, b = _hex_rgb(color)
        font = "/F2" if bold else "/F1"
        self.ops.append(
            f"BT {font} {size:.1f} Tf {r:.3f} {g:.3f} {b:.3f} rg 1 0 0 1 {x:.2f} {y:.2f} Tm ({_pdf_safe(s)}) Tj ET"
        )

    def centered_text(self, cx: float, y_top: float, s: str, size: float = 12, bold: bool = False, color: str = INK_NAVY):
        self.text(cx - text_width(s, size, bold) / 2.0, y_top, s, size=size, bold=bold, color=color)

    def wrapped(self, x: float, y_top: float, s: str, max_chars: int, size: float = 11, leading: float = 15, bold: bool = False, color: str = INK_SLATE) -> float:
        y = y_top
        # max_chars states the column width, at half an em per character.
        for line in _wrap_text(s, max_chars * size * 0.5, size, bold):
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

    def embed(font: _Font) -> int:
        packed = zlib.compress(font.data, 9)
        file_id = add_obj(
            f"<< /Length {len(packed)} /Length1 {len(font.data)} /Filter /FlateDecode >>\nstream\n".encode("ascii")
            + packed + b"\nendstream"
        )
        box = " ".join(str(v) for v in font.bbox)
        descriptor_id = add_obj(
            f"<< /Type /FontDescriptor /FontName /{font.name} /Flags 32 /FontBBox [{box}] "
            f"/ItalicAngle 0 /Ascent {font.ascent} /Descent {font.descent} "
            f"/CapHeight {font.ascent} /StemV {font.stem_v} /FontFile2 {file_id} 0 R >>".encode("ascii")
        )
        widths = " ".join(str(font.widths[code]) for code in range(32, 127))
        return add_obj(
            f"<< /Type /Font /Subtype /TrueType /BaseFont /{font.name} /FirstChar 32 /LastChar 126 "
            f"/Widths [{widths}] /Encoding /WinAnsiEncoding /FontDescriptor {descriptor_id} 0 R >>".encode("ascii")
        )

    f1 = embed(BODY_FONT)
    f2 = embed(HEADING_FONT)

    page_ids: list[int] = []
    pages_id = add_obj(b"")

    for p in pages:
        raw = p.stream()
        cid = add_obj(f"<< /Length {len(raw)} >>\nstream\n".encode("ascii") + raw + b"\nendstream")
        pid = add_obj(
            f"<< /Type /Page /Parent {pages_id} 0 R /MediaBox [0 0 {p.w:.0f} {p.h:.0f}] "
            f"/Resources << /Font << /F1 {f1} 0 R /F2 {f2} 0 R >> >> /Contents {cid} 0 R >>".encode("ascii")
        )
        page_ids.append(pid)

    kids = " ".join(f"{pid} 0 R" for pid in page_ids)
    objects[pages_id - 1] = f"<< /Type /Pages /Count {len(page_ids)} /Kids [ {kids} ] >>".encode("ascii")
    cat_id = add_obj(f"<< /Type /Catalog /Pages {pages_id} 0 R >>".encode("ascii"))

    out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = [0]
    for idx, obj in enumerate(objects, start=1):
        offsets.append(len(out))
        out.extend(f"{idx} 0 obj\n".encode("ascii"))
        out.extend(obj)
        out.extend(b"\nendobj\n")

    xref_pos = len(out)
    out.extend(f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode("ascii"))
    for off in offsets[1:]:
        out.extend(f"{off:010d} 00000 n \n".encode("ascii"))
    out.extend(f"trailer\n<< /Size {len(objects) + 1} /Root {cat_id} 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("ascii"))
    return bytes(out)


def render_deck_pdf() -> bytes:
    W, H = 960.0, 540.0
    pages: list[PdfCanvas] = []

    for idx, s in enumerate(SLIDES, start=1):
        c = PdfCanvas(W, H)
        kind = s["kind"]

        if kind == "hero_split":
            c.rect(0, 0, 560, H, fill=BG_ICE)
            c.rect(560, 0, W - 560, H, fill=VIOLET_LIGHT)
            c.text(48, 32, s["top_left"], size=10, bold=True, color=INK_NAVY)
            c.text(350, 32, s["top_right"], size=9.5, bold=True, color=INK_SLATE)
            c.text(48, 175, s["kicker"], size=10, bold=True, color=VIOLET)
            c.wrapped(48, 205, s["title"], max_chars=24, size=42, leading=48, bold=True, color=INK_NAVY)
            c.wrapped(48, 325, s["subtitle"], max_chars=44, size=14, leading=20, color=INK_SLATE)

            # Right mockup phone/app card
            mx, my, mw, mh = 602, 72, 310, 396
            c.rect(mx, my, mw, mh, fill=INK_NAVY, stroke="B4AEFF", lw=2)
            c.rect(mx + 14, my + 16, mw - 28, 38, fill=VIOLET)
            c.text(mx + 26, my + 29, s["mockup_title"], size=13, bold=True, color="FFFFFF")
            cy = my + 72
            for k, v in s["mockup_items"]:
                c.rect(mx + 14, cy, mw - 28, 68, fill="1E245C", stroke="3A428A", lw=0.8)
                c.text(mx + 24, cy + 12, k, size=10.5, bold=True, color="A5B4FC")
                c.wrapped(mx + 24, cy + 30, v, max_chars=36, size=9.8, leading=13, color="E2E8F0")
                cy += 78

        elif kind == "mission_violet":
            c.rect(0, 0, W, H, fill=VIOLET_LIGHT)
            c.centered_text(W / 2, 155, s["kicker"], size=11, bold=True, color="E4E2FC")
            lines = _wrap_text(s["statement"], 760, 26, True)
            y = 195
            for ln in lines:
                c.centered_text(W / 2, y, ln, size=26, bold=True, color="FFFFFF")
                y += 34
            c.centered_text(W / 2, y + 20, s["sub"], size=12, color="E4E2FC")

        elif kind == "overview_chart":
            c.rect(0, 0, W, H, fill=BG_ICE)
            c.text(48, 34, s["kicker"], size=10.5, bold=True, color=VIOLET)
            c.wrapped(48, 62, s["title"], max_chars=34, size=24, leading=30, bold=True, color=INK_NAVY)

            y = 158
            for head, desc in s["highlights"]:
                c.rect(48, y, 420, 96, fill=BG_WHITE, stroke=BORDER_SOFT)
                c.rect(48, y, 5, 96, fill=VIOLET)
                c.text(64, y + 14, head, size=12, bold=True, color=INK_NAVY)
                c.wrapped(64, y + 36, desc, max_chars=48, size=10.5, leading=14.5, color=INK_SLATE)
                y += 108

            # Bar chart panel
            bx, by, bw, bh = 500, 158, 412, 312
            c.rect(bx, by, bw, bh, fill=BG_WHITE, stroke=BORDER_SOFT)
            c.text(bx + 20, by + 18, s["chart_title"], size=9.5, bold=True, color=VIOLET)
            max_val = 250.0
            base_y = by + 258
            for i, (lbl, val, txt) in enumerate(s["bars"]):
                bar_h = (val / max_val) * 185.0
                bar_x = bx + 30 + i * 74
                c.rect(bar_x, base_y - bar_h, 42, bar_h, fill=VIOLET if i >= 3 else VIOLET_LIGHT)
                c.centered_text(bar_x + 21, base_y - bar_h - 18, txt, size=9.5, bold=True, color=INK_NAVY)
                c.centered_text(bar_x + 21, base_y + 10, lbl, size=9, color=INK_SLATE)

        elif kind == "split_50_50":
            c.rect(0, 0, 480, H, fill=BG_ICE)
            c.rect(480, 0, 480, H, fill=VIOLET_LIGHT)
            c.centered_text(240, 95, s["left_kicker"], size=10.5, bold=True, color=VIOLET)
            y = 132
            for ln in _wrap_text(s["left_q"], 400, 22, True):
                c.centered_text(240, y, ln, size=22, bold=True, color=INK_NAVY)
                y += 28
            py = y + 26
            for pt in s["left_points"]:
                c.rect(48, py, 384, 58, fill=BG_WHITE, stroke=BORDER_SOFT)
                c.wrapped(62, py + 12, pt, max_chars=45, size=10.5, leading=14, color=INK_SLATE)
                py += 68

            c.centered_text(720, 95, s["right_kicker"], size=10.5, bold=True, color="E4E2FC")
            y = 132
            for ln in _wrap_text(s["right_q"], 400, 22, True):
                c.centered_text(720, y, ln, size=22, bold=True, color="FFFFFF")
                y += 28
            py = y + 26
            for pt in s["right_points"]:
                c.rect(528, py, 384, 58, fill=VIOLET, stroke="9D96FF", lw=0.8)
                c.wrapped(542, py + 12, pt, max_chars=45, size=10.5, leading=14, color="FFFFFF")
                py += 68

        elif kind == "market_circles":
            c.rect(0, 0, W, H, fill=BG_WHITE)
            c.text(48, 36, s["kicker"], size=10.5, bold=True, color=VIOLET)
            c.wrapped(48, 62, s["title"], max_chars=42, size=20, leading=26, bold=True, color=INK_NAVY)

            y = 138
            for head, desc in s["tiers"]:
                c.text(48, y, head, size=11.5, bold=True, color=INK_NAVY)
                y = c.wrapped(48, y + 18, desc, max_chars=52, size=10, leading=14, color=INK_SLATE) + 16

            # Concentric circles (bottom-anchored inside TAM)
            cx = 700.0
            radii = [180.0, 134.0, 90.0, 52.0]
            bottom_y = 468.0
            for (tag, sub, col), rad in zip(s["circles"], radii):
                cy = bottom_y - rad
                c.circle(cx, cy, rad, fill=col)
                c.centered_text(cx, cy - rad + (18 if rad > 60 else 28), f"{tag}: {sub}", size=9.5 if rad > 60 else 9, bold=True, color=INK_NAVY if rad > 110 else "FFFFFF")

        elif kind == "solution_3col":
            c.rect(0, 0, W, H, fill=BG_ICE)
            c.text(48, 40, s["kicker"], size=10.5, bold=True, color=VIOLET)
            c.wrapped(48, 68, s["title"], max_chars=44, size=24, leading=30, bold=True, color=INK_NAVY)

            cw = 272.0
            for i, (head, band, desc) in enumerate(s["cols"]):
                cx = 48 + i * (cw + 24)
                c.rect(cx, 158, cw, 310, fill=BG_WHITE, stroke=BORDER_SOFT)
                c.rect(cx, 158, cw, 92, fill=band)
                c.centered_text(cx + cw / 2, 196, head, size=13, bold=True, color=INK_NAVY)
                c.wrapped(cx + 20, 272, desc, max_chars=31, size=11, leading=16, color=INK_SLATE)

        elif kind == "tech_split":
            c.rect(0, 0, 590, H, fill=BG_ICE)
            c.rect(590, 0, W - 590, H, fill=VIOLET_LIGHT)
            c.text(48, 36, s["kicker"], size=10.5, bold=True, color=VIOLET)
            c.wrapped(48, 62, s["title"], max_chars=38, size=21, leading=26, bold=True, color=INK_NAVY)

            y = 142
            for head, desc in s["bullets"]:
                c.rect(48, y, 508, 82, fill=BG_WHITE, stroke=BORDER_SOFT)
                c.rect(48, y, 5, 82, fill=VIOLET)
                c.text(64, y + 10, head, size=11, bold=True, color=INK_NAVY)
                c.wrapped(64, y + 27, desc, max_chars=66, size=9.5, leading=13, color=INK_SLATE)
                y += 88

            c.rect(620, 88, 300, 380, fill=INK_NAVY, stroke="B4AEFF", lw=1.5)
            c.text(642, 112, s["panel_title"], size=14, bold=True, color="FFFFFF")
            py = 156
            for k, v in s["panel_rows"]:
                c.rect(642, py, 256, 66, fill="1E245C", stroke="3A428A", lw=0.8)
                c.text(654, py + 12, k, size=10, bold=True, color="A5B4FC")
                c.wrapped(654, py + 30, v, max_chars=30, size=10, leading=13.5, color="FFFFFF")
                py += 76

        elif kind == "edge_business":
            c.rect(0, 0, W, H, fill=BG_ICE)
            c.text(48, 34, s["kicker"], size=10.5, bold=True, color=VIOLET)
            c.wrapped(48, 60, s["title"], max_chars=48, size=22, leading=28, bold=True, color=INK_NAVY)

            # Left comparison table
            tx, ty, tw = 48, 128, 520
            c.rect(tx, ty, tw, 30, fill=INK_NAVY)
            col_w = [145, 165, 210]
            cx = tx
            for h_txt, wc in zip(s["table_headers"], col_w):
                c.text(cx + 10, ty + 9, h_txt, size=10, bold=True, color="FFFFFF")
                cx += wc
            for r_i, row in enumerate(s["table_rows"]):
                ry = ty + 30 + r_i * 78
                c.rect(tx, ry, tw, 78, fill=BG_WHITE if r_i % 2 == 0 else VIOLET_MIST, stroke=BORDER_SOFT, lw=0.7)
                cx = tx
                for c_i, (cell, wc) in enumerate(zip(row, col_w)):
                    c.wrapped(cx + 10, ry + 14, cell, max_chars=int(wc / 6.2), size=10, leading=14, bold=(c_i == 0), color=INK_NAVY if c_i == 0 else INK_SLATE)
                    cx += wc

            # Right pricing cards
            rx, rw = 592, 320
            py = 128
            for head, price, desc in s["plans"]:
                c.rect(rx, py, rw, 102, fill=BG_WHITE, stroke=BORDER_SOFT)
                c.rect(rx, py, rw, 5, fill=VIOLET)
                c.text(rx + 16, py + 14, head, size=11, bold=True, color=VIOLET)
                c.text(rx + 16, py + 34, price, size=17, bold=True, color=INK_NAVY)
                c.wrapped(rx + 16, py + 62, desc, max_chars=40, size=10, leading=13.5, color=INK_SLATE)
                py += 116

        elif kind == "risks_table":
            c.rect(0, 0, W, H, fill=BG_ICE)
            c.text(48, 34, s["kicker"], size=10.5, bold=True, color=VIOLET)
            c.wrapped(48, 60, s["title"], max_chars=52, size=22, leading=28, bold=True, color=INK_NAVY)

            tx, ty, tw = 48, 128, W - 96
            c.rect(tx, ty, tw, 32, fill=INK_NAVY)
            col_w = [225, 235, tw - 460]
            cx = tx
            for h_txt, wc in zip(s["headers"], col_w):
                c.text(cx + 12, ty + 10, h_txt, size=10.5, bold=True, color="FFFFFF")
                cx += wc
            for r_i, row in enumerate(s["rows"]):
                ry = ty + 32 + r_i * 80
                c.rect(tx, ry, tw, 80, fill=BG_WHITE if r_i % 2 == 0 else VIOLET_MIST, stroke=BORDER_SOFT, lw=0.7)
                cx = tx
                for c_i, (cell, wc) in enumerate(zip(row, col_w)):
                    c.wrapped(cx + 12, ry + 14, cell, max_chars=int(wc / 6.3), size=10.5, leading=14.5, bold=(c_i == 0), color=INK_NAVY if c_i == 0 else INK_SLATE)
                    cx += wc

        elif kind == "roadmap_kpis":
            c.rect(0, 0, W, H, fill=BG_ICE)
            c.text(48, 34, s["kicker"], size=10.5, bold=True, color=VIOLET)
            c.wrapped(48, 60, s["title"], max_chars=50, size=22, leading=28, bold=True, color=INK_NAVY)

            kw = 200.0
            for i, (num, lbl) in enumerate(s["kpis"]):
                kx = 48 + i * (kw + 21)
                c.rect(kx, 114, kw, 84, fill=BG_WHITE, stroke=BORDER_SOFT)
                c.rect(kx, 114, kw, 5, fill=VIOLET)
                c.text(kx + 16, 130, num, size=22, bold=True, color=INK_NAVY)
                c.text(kx + 16, 166, lbl, size=9.5, color=INK_SLATE)

            py = 220
            for head, desc in s["phases"]:
                c.rect(48, py, W - 96, 52, fill=BG_WHITE, stroke=BORDER_SOFT)
                c.rect(48, py, 235, 52, fill=VIOLET)
                c.text(62, py + 19, head, size=11, bold=True, color="FFFFFF")
                c.wrapped(298, py + 18, desc, max_chars=82, size=10.5, leading=14, color=INK_NAVY)
                py += 60

            c.rect(48, 466, W - 96, 28, fill=INK_NAVY)
            c.centered_text(W / 2, 475, s["footer"], size=9.5, bold=True, color="C7D2FE")

        # Slide footer
        footer_col = "E4E2FC" if kind == "mission_violet" else INK_SLATE
        c.text(48, 512, "Sol Aavanam | Scaler + Wispr Hackathon", size=9, color=footer_col)
        c.text(W - 96, 512, f"Slide {idx} / {len(SLIDES)}", size=9, bold=True, color=footer_col)
        pages.append(c)

    return compile_pdf(pages)


def render_brief_pdf() -> bytes:
    """2-page A4 evaluation brief matching the VC theme and verified architecture."""
    W, H = 595.0, 842.0
    pages: list[PdfCanvas] = []

    p1 = PdfCanvas(W, H)
    p1.rect(0, 0, W, H, fill=BG_WHITE)
    p1.rect(0, 0, W, 88, fill=INK_NAVY)
    p1.rect(0, 88, W, 5, fill=VIOLET)
    p1.text(36, 22, "SOL AAVANAM  --  HACKATHON EVALUATION BRIEF", size=17, bold=True, color="FFFFFF")
    p1.text(36, 48, "Speak in Tamil, Telugu, Hindi, or Kannada. Get a typed, print-ready document.", size=11, color="E4E2FC")
    p1.text(36, 65, "Scaler + Wispr Hackathon  |  github.com/Riyasyacub/sol_aavanam", size=9.5, color="A5B4FC")

    y = 108
    p1.text(36, y, "1. SUBMISSION CHECKLIST & EVALUATION LINKS", size=12, bold=True, color=VIOLET)
    y += 20
    items = [
        ("01. GitHub Repository", "https://github.com/Riyasyacub/sol_aavanam (FastAPI + SQLite + Tests)"),
        ("02. Pitch Deck (PPTX / PDF)", "Sol_Aavanam_Pitch_Deck.pptx & Sol_Aavanam_Pitch_Deck.pdf (10 slides)"),
        ("03. Live Hub & Prototype", "https://riyasyacub.github.io/sol_aavanam/ (Interactive demo + deck)"),
        ("04. Local Run (Docker)", "docker compose up --build  ->  http://localhost:8000"),
    ]
    for k, v in items:
        p1.rect(36, y, W - 72, 26, fill=BG_ICE, stroke=BORDER_SOFT, lw=0.6)
        p1.text(44, y + 8, k, size=9.5, bold=True, color=INK_NAVY)
        p1.text(192, y + 8, v, size=9.2, color=INK_SLATE)
        y += 30

    y += 12
    p1.text(36, y, "2. JURY SCORING MATRIX COVERAGE (25% EACH)", size=12, bold=True, color=VIOLET)
    y += 20
    pillars = [
        ("Problem & Market (25%)", VIOLET,
         "Outside register offices & police stations, getting a document takes 2 people (one dictates, one types). "
         "Beachhead: regional typing centres, e-Sevai shops & advocates' clerks. Sarvam cost ~Rs. 3-5/doc vs Rs. 20-100+ shop fee."),
        ("Competitive Edge (25%)", TEAL_ACCENT,
         "Sell TO the typist instead of fighting them. Shops paste existing formats -> AI extracts blanks without rewriting boilerplate -> "
         "public templates earn usage credits in SQLite. Packs from Rs. 499/25 docs vs Rs. 1,899+ online portals."),
        ("Technical Depth (25%)", INK_NAVY,
         "Browser PCM silence compression (~0.3s) + smart Sarvam quick/batch STT (saaras:v4) + multi-turn /extract with `only` blank fields "
         "driven by live UI chips & 'What to mention' checklist + 112/3 survey restore, virama-aware Check This flags, OOXML .docx & bulbul:v3 TTS."),
        ("Risks & Mitigation (25%)", AMBER_ACCENT,
         "Check This flags + source sentences + Read Aloud audio review to catch AI role swaps or noise; "
         "DPDP-ready zero transcript DB + Sarvam training opt-out; per-IP rate limiter + daily INR spending cap; desktop-first pilot."),
    ]
    for head, col, body in pillars:
        p1.rect(36, y, W - 72, 86, fill=BG_WHITE, stroke=BORDER_SOFT, lw=0.7)
        p1.rect(36, y, 5, 86, fill=col)
        p1.text(50, y + 10, head, size=10.5, bold=True, color=col)
        p1.wrapped(50, y + 28, body, max_chars=88, size=9.2, leading=13, color=INK_SLATE)
        y += 94

    y += 6
    p1.text(36, y, "3. VERIFIED ENGINEERING INVENTORY", size=12, bold=True, color=VIOLET)
    y += 18
    for st in [
        "Automated Tests: 86 Python tests (pytest) + 31 JavaScript unit tests (node --test) = 117/117 passing.",
        "Extraction Evals: 6-case eval suite testing colloquial Tanglish -> formal tone, IST dates & survey numbers.",
        "Zero-Build Frontend: Vanilla HTML, CSS and JavaScript; dual English + Tamil/Telugu/Hindi/Kannada UI.",
    ]:
        p1.text(44, y, f"* {st}", size=9.5, color=INK_NAVY)
        y += 15

    p1.text(36, H - 28, "Sol Aavanam | Evaluation Brief", size=8.5, color=INK_SLATE)
    p1.text(W - 85, H - 28, "Page 1 / 2", size=8.5, bold=True, color=INK_NAVY)
    pages.append(p1)

    p2 = PdfCanvas(W, H)
    p2.rect(0, 0, W, H, fill=BG_WHITE)
    p2.rect(0, 0, W, 42, fill=INK_NAVY)
    p2.text(36, 14, "SOL AAVANAM  --  4-MINUTE LIVE DEMO SCRIPT & REPOSITORY MODULES", size=11.5, bold=True, color="FFFFFF")

    y = 62
    p2.text(36, y, "4. RECOMMENDED 4-MINUTE ROUND 1 DEMO SCRIPT", size=12, bold=True, color=VIOLET)
    y += 20
    demo_steps = [
        ("0:00 - 0:40 | Problem", "Explain the two-person registrar-office typing bottleneck and unit economics (Rs. 3-5 AI cost vs Rs. 20-100+ typist fee)."),
        ("0:40 - 1:30 | Speak Out of Order", "Select Tamil + House Rental Agreement. Dictate rent, advance, and parties -- omitting start_date & witnesses."),
        ("1:30 - 2:20 | 2nd Voice Turn", "Show live extracted chips & 'What to mention' checklist; add a 2nd voice turn ('next month 1st for 11 months') via /extract with `only` blank fields & computed end_date."),
        ("2:20 - 3:10 | Grounded Preview", "Show calculated end_date, Indian rupees in words, 'Check this' grounding badges, source sentences & Read Aloud (bulbul:v3)."),
        ("3:10 - 4:00 | Export & Typist Edge", "Show Print/PDF + .docx export + Paste-Your-Own-Format custom template + 12-week pilot roadmap."),
    ]
    for head, desc in demo_steps:
        p2.rect(36, y, W - 72, 48, fill=BG_ICE, stroke=BORDER_SOFT, lw=0.6)
        p2.text(46, y + 8, head, size=9.8, bold=True, color=INK_NAVY)
        p2.wrapped(46, y + 23, desc, max_chars=88, size=9.2, leading=12.5, color=INK_SLATE)
        y += 53

    y += 14
    p2.text(36, y, "5. KEY MODULES IN REPOSITORY", size=12, bold=True, color=VIOLET)
    y += 20
    modules = [
        ("app/static/documents.js & followup.js", "Live UI multi-turn voice intake showing extracted chips, 'What to mention' progress, /extract `only` turns & JS end_date."),
        ("app/flow.py & app/sessions_api.py", "Optional backend LangGraph StateGraph endpoints (/session, /answer) kept in codebase alongside stateless /extract."),
        ("app/grounding.py", "Survey number restoration (112/3), Indic virama-aware Check This flags, source-sentence attribution."),
        ("app/extraction.py & correction.py", "Sarvam-105B JSON extraction, formal persona rewriting, digit-preserving grammar diff."),
        ("app/sarvam.py & sarvam_batch.py", "Smart <=29s quick STT vs >29s batch job orchestration with exponential backoff polling."),
        ("app/templates_api.py & typists_api.py", "Custom template blank detection (no text rewrite) + SQLite scrypt auth & usage-credit ledger."),
        ("app/docx_export.py, tts.py & safety.py", "Pure-Python OOXML .docx, Sarvam bulbul:v3 Read Aloud, per-IP rate limit & daily INR spend cap."),
    ]
    for mod, desc in modules:
        p2.rect(36, y, W - 72, 42, fill=BG_WHITE, stroke=BORDER_SOFT, lw=0.6)
        p2.text(44, y + 7, mod, size=9.3, bold=True, color=VIOLET)
        p2.wrapped(44, y + 20, desc, max_chars=96, size=8.8, leading=11.5, color=INK_SLATE)
        y += 46

    p2.text(36, H - 28, "Sol Aavanam | Evaluation Brief", size=8.5, color=INK_SLATE)
    p2.text(W - 85, H - 28, "Page 2 / 2", size=8.5, bold=True, color=INK_NAVY)
    pages.append(p2)

    return compile_pdf(pages)


# ---------------------------------------------------------------------------
# Pure-Python 16:9 OOXML .pptx Generator (VC Pitch Deck theme)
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
<a:theme xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" name="SolAavanamVC">
  <a:themeElements>
    <a:clrScheme name="SolAavanamVC">
      <a:dk1><a:srgbClr val="0F1442"/></a:dk1>
      <a:lt1><a:srgbClr val="FFFFFF"/></a:lt1>
      <a:dk2><a:srgbClr val="474D70"/></a:dk2>
      <a:lt2><a:srgbClr val="F4F5FE"/></a:lt2>
      <a:accent1><a:srgbClr val="6E63F5"/></a:accent1>
      <a:accent2><a:srgbClr val="8A80FF"/></a:accent2>
      <a:accent3><a:srgbClr val="0F766E"/></a:accent3>
      <a:accent4><a:srgbClr val="B45309"/></a:accent4>
      <a:accent5><a:srgbClr val="1E245C"/></a:accent5>
      <a:accent6><a:srgbClr val="E4E2FC"/></a:accent6>
      <a:hlink><a:srgbClr val="6E63F5"/></a:hlink>
      <a:folHlink><a:srgbClr val="8A80FF"/></a:folHlink>
    </a:clrScheme>
    <a:fontScheme name="SolAavanamVC">
      <a:majorFont><a:latin typeface="Plus Jakarta Sans"/><a:ea typeface=""/><a:cs typeface=""/></a:majorFont>
      <a:minorFont><a:latin typeface="Poppins"/><a:ea typeface=""/><a:cs typeface=""/></a:minorFont>
    </a:fontScheme>
    <a:fmtScheme name="SolAavanamVC">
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

PT_TO_EMU = 12700


def _emu(pt: float) -> int:
    return int(round(pt * PT_TO_EMU))


def _shape(
    shape_id: int,
    x_pt: float,
    y_pt: float,
    w_pt: float,
    h_pt: float,
    *,
    geom: str = "rect",
    fill: str | None = None,
    line: str | None = None,
    align: str = "l",
    anchor: str = "t",
    paragraphs: list[tuple[str, int, bool, str]] | None = None,
) -> str:
    fill_xml = f'<a:solidFill><a:srgbClr val="{fill}"/></a:solidFill>' if fill else "<a:noFill/>"
    line_xml = f'<a:ln w="9525"><a:solidFill><a:srgbClr val="{line}"/></a:solidFill></a:ln>' if line else '<a:ln><a:noFill/></a:ln>'
    if paragraphs:
        chunks = []
        for text, sz_pt, bold, color in paragraphs:
            b_attr = ' b="1"' if bold else ""
            face = "Plus Jakarta Sans" if bold or sz_pt >= 16 else "Poppins"
            chunks.append(
                f'<a:p><a:pPr marL="0" indent="0" algn="{align}"><a:spcAft><a:spcPts val="350"/></a:spcAft></a:pPr>'
                f'<a:r><a:rPr lang="en-US" sz="{sz_pt * 100}"{b_attr} dirty="0">'
                f'<a:solidFill><a:srgbClr val="{color}"/></a:solidFill>'
                f'<a:latin typeface="{face}"/><a:cs typeface="{face}"/>'
                f'</a:rPr><a:t>{escape(text)}</a:t></a:r></a:p>'
            )
        p_xml = "".join(chunks)
    else:
        p_xml = '<a:p><a:endParaRPr lang="en-US"/></a:p>'

    return (
        f'<p:sp><p:nvSpPr><p:cNvPr id="{shape_id}" name="S{shape_id}"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>'
        f'<p:spPr><a:xfrm><a:off x="{_emu(x_pt)}" y="{_emu(y_pt)}"/><a:ext cx="{_emu(w_pt)}" cy="{_emu(h_pt)}"/></a:xfrm>'
        f'<a:prstGeom prst="{geom}"><a:avLst/></a:prstGeom>{fill_xml}{line_xml}</p:spPr>'
        f'<p:txBody><a:bodyPr wrap="square" lIns="76200" tIns="50800" rIns="76200" bIns="50800" anchor="{anchor}"/><a:lstStyle/>{p_xml}</p:txBody></p:sp>'
    )


def _table(shape_id: int, x_pt: float, y_pt: float, col_widths_pt: list[float], headers: list[str], rows: list[list[str]], row_h_pt: float = 64) -> str:
    total_w = sum(col_widths_pt)
    total_h = 30 + row_h_pt * len(rows)
    grid_cols = "".join(f'<a:gridCol w="{_emu(w)}"/>' for w in col_widths_pt)

    def cell(txt: str, fill: str, sz: int, bold: bool, color: str) -> str:
        b_attr = ' b="1"' if bold else ""
        face = "Plus Jakarta Sans" if bold else "Poppins"
        return (
            f'<a:tc><a:txBody><a:bodyPr wrap="square" lIns="60000" tIns="45000" rIns="60000" bIns="45000"/>'
            f'<a:lstStyle/><a:p><a:r><a:rPr lang="en-US" sz="{sz * 100}"{b_attr}>'
            f'<a:solidFill><a:srgbClr val="{color}"/></a:solidFill><a:latin typeface="{face}"/><a:cs typeface="{face}"/></a:rPr><a:t>{escape(txt)}</a:t></a:r></a:p></a:txBody>'
            f'<a:tcPr><a:solidFill><a:srgbClr val="{fill}"/></a:solidFill></a:tcPr></a:tc>'
        )

    tr_xml = [f'<a:tr h="{_emu(30)}">' + "".join(cell(h, INK_NAVY, 10, True, "FFFFFF") for h in headers) + "</a:tr>"]
    for r_i, row in enumerate(rows):
        bg = BG_WHITE if r_i % 2 == 0 else VIOLET_MIST
        cells = "".join(cell(c, bg, 10, i == 0, INK_NAVY if i == 0 else INK_SLATE) for i, c in enumerate(row))
        tr_xml.append(f'<a:tr h="{_emu(row_h_pt)}">{cells}</a:tr>')

    return (
        f'<p:graphicFrame><p:nvGraphicFramePr><p:cNvPr id="{shape_id}" name="T{shape_id}"/><p:cNvGraphicFramePr><a:graphicFrameLocks noGrp="1"/></p:cNvGraphicFramePr><p:nvPr/></p:nvGraphicFramePr>'
        f'<p:xfrm><a:off x="{_emu(x_pt)}" y="{_emu(y_pt)}"/><a:ext cx="{_emu(total_w)}" cy="{_emu(total_h)}"/></p:xfrm>'
        f'<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/table">'
        f'<a:tbl><a:tblPr firstRow="1" bandRow="1"/><a:tblGrid>{grid_cols}</a:tblGrid>{"".join(tr_xml)}</a:tbl>'
        f'</a:graphicData></a:graphic></p:graphicFrame>'
    )


def _slide_xml(s: dict, idx: int, total: int) -> str:
    W, H = 960.0, 540.0
    kind = s["kind"]
    shapes: list[str] = []
    sid = 2

    if kind == "hero_split":
        shapes.append(_shape(sid, 0, 0, 560, H, fill=BG_ICE)); sid += 1
        shapes.append(_shape(sid, 560, 0, W - 560, H, fill=VIOLET_LIGHT)); sid += 1
        shapes.append(_shape(sid, 48, 28, 280, 24, paragraphs=[(s["top_left"], 10, True, INK_NAVY)])); sid += 1
        shapes.append(_shape(sid, 340, 28, 210, 24, paragraphs=[(s["top_right"], 9, True, INK_SLATE)])); sid += 1
        shapes.append(_shape(sid, 48, 165, 480, 24, paragraphs=[(s["kicker"], 10, True, VIOLET)])); sid += 1
        shapes.append(_shape(sid, 48, 195, 480, 120, paragraphs=[("SOL AAVANAM (சொல் ஆவணம்)", 36, True, INK_NAVY), ("PITCH DECK", 36, True, INK_NAVY)])); sid += 1
        shapes.append(_shape(sid, 48, 325, 480, 60, paragraphs=[(s["subtitle"], 14, False, INK_SLATE)])); sid += 1

        mx, my, mw, mh = 602, 72, 310, 396
        shapes.append(_shape(sid, mx, my, mw, mh, geom="roundRect", fill=INK_NAVY, line="B4AEFF")); sid += 1
        shapes.append(_shape(sid, mx + 14, my + 16, mw - 28, 38, fill=VIOLET, paragraphs=[(s["mockup_title"], 13, True, "FFFFFF")])); sid += 1
        cy = my + 72
        for k, v in s["mockup_items"]:
            shapes.append(_shape(sid, mx + 14, cy, mw - 28, 68, fill="1E245C", line="3A428A",
                                 paragraphs=[(k, 10, True, "A5B4FC"), (v, 10, False, "E2E8F0")])); sid += 1
            cy += 78

    elif kind == "mission_violet":
        shapes.append(_shape(sid, 0, 0, W, H, fill=VIOLET_LIGHT)); sid += 1
        shapes.append(_shape(sid, 120, 140, W - 240, 28, align="ctr", paragraphs=[(s["kicker"], 11, True, "E4E2FC")])); sid += 1
        shapes.append(_shape(sid, 100, 180, W - 200, 190, align="ctr", paragraphs=[(s["statement"], 26, True, "FFFFFF")])); sid += 1
        shapes.append(_shape(sid, 120, 385, W - 240, 48, align="ctr", paragraphs=[(s["sub"], 12, False, "E4E2FC")])); sid += 1

    elif kind == "overview_chart":
        shapes.append(_shape(sid, 0, 0, W, H, fill=BG_ICE)); sid += 1
        shapes.append(_shape(sid, 48, 30, 400, 24, paragraphs=[(s["kicker"], 10, True, VIOLET)])); sid += 1
        shapes.append(_shape(sid, 48, 56, 460, 80, paragraphs=[(s["title"], 23, True, INK_NAVY)])); sid += 1
        y = 158
        for head, desc in s["highlights"]:
            shapes.append(_shape(sid, 48, y, 420, 96, fill=BG_WHITE, line=BORDER_SOFT)); sid += 1
            shapes.append(_shape(sid, 48, y, 5, 96, fill=VIOLET)); sid += 1
            shapes.append(_shape(sid, 60, y + 8, 400, 80, paragraphs=[(head, 12, True, INK_NAVY), (desc, 10, False, INK_SLATE)])); sid += 1
            y += 108

        bx, by, bw, bh = 500, 158, 412, 312
        shapes.append(_shape(sid, bx, by, bw, bh, fill=BG_WHITE, line=BORDER_SOFT)); sid += 1
        shapes.append(_shape(sid, bx + 16, by + 12, bw - 32, 24, paragraphs=[(s["chart_title"], 9, True, VIOLET)])); sid += 1
        base_y = by + 258
        for i, (lbl, val, txt) in enumerate(s["bars"]):
            bar_h = (val / 250.0) * 185.0
            bar_x = bx + 30 + i * 74
            shapes.append(_shape(sid, bar_x, base_y - bar_h, 42, bar_h, fill=VIOLET if i >= 3 else VIOLET_LIGHT)); sid += 1
            shapes.append(_shape(sid, bar_x - 8, base_y - bar_h - 24, 58, 20, align="ctr", paragraphs=[(txt, 9, True, INK_NAVY)])); sid += 1
            shapes.append(_shape(sid, bar_x - 8, base_y + 4, 58, 22, align="ctr", paragraphs=[(lbl, 9, False, INK_SLATE)])); sid += 1

    elif kind == "split_50_50":
        shapes.append(_shape(sid, 0, 0, 480, H, fill=BG_ICE)); sid += 1
        shapes.append(_shape(sid, 480, 0, 480, H, fill=VIOLET_LIGHT)); sid += 1
        shapes.append(_shape(sid, 48, 86, 384, 24, align="ctr", paragraphs=[(s["left_kicker"], 10, True, VIOLET)])); sid += 1
        shapes.append(_shape(sid, 48, 118, 384, 90, align="ctr", paragraphs=[(s["left_q"], 20, True, INK_NAVY)])); sid += 1
        py = 230
        for pt in s["left_points"]:
            shapes.append(_shape(sid, 48, py, 384, 58, fill=BG_WHITE, line=BORDER_SOFT, paragraphs=[(pt, 10, False, INK_SLATE)])); sid += 1
            py += 68

        shapes.append(_shape(sid, 528, 86, 384, 24, align="ctr", paragraphs=[(s["right_kicker"], 10, True, "E4E2FC")])); sid += 1
        shapes.append(_shape(sid, 528, 118, 384, 90, align="ctr", paragraphs=[(s["right_q"], 20, True, "FFFFFF")])); sid += 1
        py = 230
        for pt in s["right_points"]:
            shapes.append(_shape(sid, 528, py, 384, 58, fill=VIOLET, line="9D96FF", paragraphs=[(pt, 10, False, "FFFFFF")])); sid += 1
            py += 68

    elif kind == "market_circles":
        shapes.append(_shape(sid, 0, 0, W, H, fill=BG_WHITE)); sid += 1
        shapes.append(_shape(sid, 48, 34, 440, 24, paragraphs=[(s["kicker"], 10, True, VIOLET)])); sid += 1
        shapes.append(_shape(sid, 48, 60, 450, 62, paragraphs=[(s["title"], 20, True, INK_NAVY)])); sid += 1
        y = 136
        for head, desc in s["tiers"]:
            shapes.append(_shape(sid, 48, y, 435, 76, paragraphs=[(head, 11, True, INK_NAVY), (desc, 10, False, INK_SLATE)])); sid += 1
            y += 84

        cx = 700.0
        radii = [180.0, 134.0, 90.0, 52.0]
        bottom_y = 468.0
        for (tag, sub, col), rad in zip(s["circles"], radii):
            top_y = bottom_y - 2 * rad
            shapes.append(_shape(sid, cx - rad, top_y, 2 * rad, 2 * rad, geom="ellipse", fill=col)); sid += 1
            lbl_y = top_y + (16 if rad > 60 else 36)
            shapes.append(_shape(sid, cx - rad + 10, lbl_y, 2 * rad - 20, 32, align="ctr",
                                 paragraphs=[(f"{tag}: {sub}", 9, True, INK_NAVY if rad > 110 else "FFFFFF")])); sid += 1

    elif kind == "solution_3col":
        shapes.append(_shape(sid, 0, 0, W, H, fill=BG_ICE)); sid += 1
        shapes.append(_shape(sid, 48, 36, 480, 24, paragraphs=[(s["kicker"], 10, True, VIOLET)])); sid += 1
        shapes.append(_shape(sid, 48, 64, 720, 64, paragraphs=[(s["title"], 23, True, INK_NAVY)])); sid += 1
        cw = 272.0
        for i, (head, band, desc) in enumerate(s["cols"]):
            cx = 48 + i * (cw + 24)
            shapes.append(_shape(sid, cx, 158, cw, 310, fill=BG_WHITE, line=BORDER_SOFT)); sid += 1
            shapes.append(_shape(sid, cx, 158, cw, 92, fill=band, align="ctr", anchor="ctr", paragraphs=[(head, 13, True, INK_NAVY)])); sid += 1
            shapes.append(_shape(sid, cx + 14, 266, cw - 28, 186, paragraphs=[(desc, 11, False, INK_SLATE)])); sid += 1

    elif kind == "tech_split":
        shapes.append(_shape(sid, 0, 0, 590, H, fill=BG_ICE)); sid += 1
        shapes.append(_shape(sid, 590, 0, W - 590, H, fill=VIOLET_LIGHT)); sid += 1
        shapes.append(_shape(sid, 48, 32, 480, 24, paragraphs=[(s["kicker"], 10, True, VIOLET)])); sid += 1
        shapes.append(_shape(sid, 48, 58, 515, 68, paragraphs=[(s["title"], 20, True, INK_NAVY)])); sid += 1
        y = 142
        for head, desc in s["bullets"]:
            shapes.append(_shape(sid, 48, y, 508, 76, fill=BG_WHITE, line=BORDER_SOFT)); sid += 1
            shapes.append(_shape(sid, 48, y, 5, 76, fill=VIOLET)); sid += 1
            shapes.append(_shape(sid, 58, y + 6, 490, 66, paragraphs=[(head, 11, True, INK_NAVY), (desc, 9, False, INK_SLATE)])); sid += 1
            y += 86

        shapes.append(_shape(sid, 620, 88, 300, 380, geom="roundRect", fill=INK_NAVY, line="B4AEFF")); sid += 1
        shapes.append(_shape(sid, 636, 106, 268, 32, paragraphs=[(s["panel_title"], 14, True, "FFFFFF")])); sid += 1
        py = 156
        for k, v in s["panel_rows"]:
            shapes.append(_shape(sid, 642, py, 256, 66, fill="1E245C", line="3A428A",
                                 paragraphs=[(k, 10, True, "A5B4FC"), (v, 10, False, "FFFFFF")])); sid += 1
            py += 76

    elif kind == "edge_business":
        shapes.append(_shape(sid, 0, 0, W, H, fill=BG_ICE)); sid += 1
        shapes.append(_shape(sid, 48, 30, 480, 24, paragraphs=[(s["kicker"], 10, True, VIOLET)])); sid += 1
        shapes.append(_shape(sid, 48, 56, 780, 56, paragraphs=[(s["title"], 22, True, INK_NAVY)])); sid += 1
        shapes.append(_table(sid, 48, 128, [145, 165, 210], s["table_headers"], s["table_rows"], row_h_pt=76)); sid += 1
        py = 128
        for head, price, desc in s["plans"]:
            shapes.append(_shape(sid, 592, py, 320, 102, fill=BG_WHITE, line=BORDER_SOFT)); sid += 1
            shapes.append(_shape(sid, 592, py, 320, 5, fill=VIOLET)); sid += 1
            shapes.append(_shape(sid, 604, py + 12, 296, 84, paragraphs=[(head, 11, True, VIOLET), (price, 16, True, INK_NAVY), (desc, 10, False, INK_SLATE)])); sid += 1
            py += 116

    elif kind == "risks_table":
        shapes.append(_shape(sid, 0, 0, W, H, fill=BG_ICE)); sid += 1
        shapes.append(_shape(sid, 48, 30, 480, 24, paragraphs=[(s["kicker"], 10, True, VIOLET)])); sid += 1
        shapes.append(_shape(sid, 48, 56, 820, 56, paragraphs=[(s["title"], 22, True, INK_NAVY)])); sid += 1
        shapes.append(_table(sid, 48, 128, [225, 235, W - 556], s["headers"], s["rows"], row_h_pt=78)); sid += 1

    elif kind == "roadmap_kpis":
        shapes.append(_shape(sid, 0, 0, W, H, fill=BG_ICE)); sid += 1
        shapes.append(_shape(sid, 48, 30, 480, 24, paragraphs=[(s["kicker"], 10, True, VIOLET)])); sid += 1
        shapes.append(_shape(sid, 48, 56, 780, 48, paragraphs=[(s["title"], 22, True, INK_NAVY)])); sid += 1
        kw = 200.0
        for i, (num, lbl) in enumerate(s["kpis"]):
            kx = 48 + i * (kw + 21)
            shapes.append(_shape(sid, kx, 114, kw, 84, fill=BG_WHITE, line=BORDER_SOFT)); sid += 1
            shapes.append(_shape(sid, kx, 114, kw, 5, fill=VIOLET)); sid += 1
            shapes.append(_shape(sid, kx + 10, 126, kw - 20, 66, paragraphs=[(num, 22, True, INK_NAVY), (lbl, 9, False, INK_SLATE)])); sid += 1

        py = 220
        for head, desc in s["phases"]:
            shapes.append(_shape(sid, 48, py, W - 96, 52, fill=BG_WHITE, line=BORDER_SOFT)); sid += 1
            shapes.append(_shape(sid, 48, py, 235, 52, fill=VIOLET, anchor="ctr", paragraphs=[(head, 11, True, "FFFFFF")])); sid += 1
            shapes.append(_shape(sid, 294, py + 6, W - 350, 40, anchor="ctr", paragraphs=[(desc, 10, False, INK_NAVY)])); sid += 1
            py += 60
        shapes.append(_shape(sid, 48, 466, W - 96, 28, fill=INK_NAVY, align="ctr", anchor="ctr", paragraphs=[(s["footer"], 9, True, "C7D2FE")])); sid += 1

    footer_col = "E4E2FC" if kind == "mission_violet" else INK_SLATE
    shapes.append(_shape(sid, 44, 504, 400, 24, paragraphs=[("Sol Aavanam | Scaler + Wispr Hackathon", 9, False, footer_col)])); sid += 1
    shapes.append(_shape(sid, W - 120, 504, 80, 24, align="r", paragraphs=[(f"Slide {idx} / {total}", 9, True, footer_col)])); sid += 1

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
