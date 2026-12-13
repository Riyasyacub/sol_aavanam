"""What the main screen offers, and what it no longer does."""
from pathlib import Path

import pytest

STATIC = Path(__file__).parent.parent / "app" / "static"


def read(name: str) -> str:
    return (STATIC / name).read_text(encoding="utf-8")


@pytest.mark.parametrize("control", ["grammar-toggle", "grammar-option", "clear-data-button"])
def test_removed_control_is_neither_on_the_page_nor_looked_for(control):
    assert control not in read("index.html")
    # A script still looking for it would fail on the missing element.
    assert [p.name for p in STATIC.glob("*.js") if control in p.read_text(encoding="utf-8")] == []


def test_confirmed_text_never_goes_through_grammar_correction():
    # Also for a browser that had the setting switched on before it was removed.
    assert "grammarCorrection" not in read("dictation.js") + read("settings.js")
    assert "Review.start" not in read("dictation.js")
