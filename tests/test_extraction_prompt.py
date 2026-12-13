from datetime import date

from app.documents import STRUCTURES
from app.extraction import build_messages
from app.grounding import needs_check


def test_prompt_includes_reference_date_for_relative_dates():
    messages = build_messages(
        STRUCTURES["rental"], "ta", "today is 13th December", today=date(2026, 12, 13)
    )
    system = messages[0]["content"]

    assert "13-12-2026" in system
    assert "previous month" in system
    assert "next year" in system
    assert "Never fill in a missing year" not in system


def test_prompt_instructs_formal_tone_rephrasing():
    messages = build_messages(
        STRUCTURES["petition"], "ta", "தண்ணி வரல", today=date(2026, 12, 13)
    )
    system = messages[0]["content"]

    assert "formal" in system.lower()
    assert "Do not correct grammar" not in system
    assert "Use only what the speaker said" not in system
    assert "loanwords" in system.lower() or "colloquial" in system.lower()
    assert "->" in system


def test_date_grounding_flags_resolved_relative_or_partial_dates():
    assert needs_check("13-12-2026", "date", "today") is True
    assert needs_check("13-12-2026", "date", "13th December") is True
    assert needs_check("13-12-2026", "date", "dated 13-12-2026") is False


def test_every_template_has_a_persona_in_the_prompt():
    for doc_id, structure in STRUCTURES.items():
        assert structure.get("persona"), f"missing persona on {doc_id}"
        system = build_messages(
            structure, "ta", "test", today=date(2026, 12, 13)
        )[0]["content"]
        assert structure["persona"] in system

    for first_person_doc in ("petition", "police", "address"):
        assert "first-person" in STRUCTURES[first_person_doc]["persona"].lower()
    for third_person_doc in ("rental", "sale"):
        assert "third-person" in STRUCTURES[third_person_doc]["persona"].lower() or "not in first person" in STRUCTURES[third_person_doc]["persona"].lower()


def test_prompt_lists_expected_format_for_each_field_type():
    system = build_messages(
        STRUCTURES["rental"], "ta", "நேற்று", today=date(2026, 12, 13)
    )[0]["content"]

    assert "start_date (date, format: DD-MM-YYYY)" in system
    assert "monthly_rent (amount, format: digits only 0-9)" in system
    assert "rent_due_day (number, format: digits 0-9" in system
    assert "owner_name (name, format:" in system
