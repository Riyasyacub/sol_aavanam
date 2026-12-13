"""The pitch deck, judge brief and hub demo built for the hackathon."""
import importlib.util
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def build():
    spec = importlib.util.spec_from_file_location(
        "build_artifacts", ROOT / "scripts" / "build_hackathon_artifacts.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize("render", ["render_deck_pdf", "render_brief_pdf"])
def test_pdf_embeds_poppins_and_plus_jakarta_sans(build, render):
    pdf = getattr(build, render)()

    assert b"/BaseFont /Poppins-Regular" in pdf
    assert b"/BaseFont /PlusJakartaSans-Bold" in pdf
    assert pdf.count(b"/FontFile2") == 2
    assert b"Helvetica" not in pdf


@pytest.mark.parametrize("render", ["render_deck_pdf", "render_brief_pdf"])
def test_pdf_text_stays_inside_its_box(build, render, monkeypatch):
    canvas = build.PdfCanvas
    draw_rect, draw_text = canvas.rect, canvas.text
    spills = []

    def rect(self, x, y_top, w, h, *args, **kwargs):
        self.__dict__.setdefault("boxes", []).append((x, y_top, w, h))
        draw_rect(self, x, y_top, w, h, *args, **kwargs)

    def text(self, x, y_top, s, size=12, bold=False, **kwargs):
        boxes = [
            b for b in self.__dict__.get("boxes", [])
            if b[0] <= x < b[0] + b[2] and b[1] <= y_top < b[1] + b[3]
        ]
        boxes = [b for b in boxes if b[2] > 12 and b[3] > 12]
        right = min((b[0] + b[2] for b in boxes), default=self.w)
        bottom = min((b[1] + b[3] for b in boxes), default=self.h)
        wide = x + build.text_width(s, size, bold) - right
        tall = y_top + size - bottom
        # A point or two below is only the tail of a letter.
        if wide > 0 or tall > 2:
            spills.append(f"wide {round(wide)}pt, tall {round(tall)}pt: {s}")
        draw_text(self, x, y_top, s, size=size, bold=bold, **kwargs)

    monkeypatch.setattr(canvas, "rect", rect)
    monkeypatch.setattr(canvas, "text", text)

    getattr(build, render)()

    assert spills == []


def test_hub_demo_asks_no_follow_up_question():
    # The app never asks one, so the demo of it must not either.
    script = (ROOT / "docs" / "demo.js").read_text(encoding="utf-8")

    assert re.findall(r'prompt(?:En)?:\s*"[^"]*\?"', script) == []
