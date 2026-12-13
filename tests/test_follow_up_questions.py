import json
from pathlib import Path

import pytest

from app.documents import STRUCTURES
from app.follow_up import QUESTIONS, calculate_end_date, next_question


def test_asks_only_for_what_is_still_missing():
    values = {"monthly_rent": "8000"}

    assert next_question("rental", values, asked=[]) == {
        "id": "money",
        "fields": ["advance_amount"],
    }


def test_does_not_repeat_a_question():
    assert next_question("rental", {}, asked=["money"])["id"] != "money"


def test_stops_after_five_questions():
    asked = ["money", "period", "parties", "witnesses", "due_day"]

    assert next_question("rental", {}, asked) is None


@pytest.mark.parametrize("doc_id", list(STRUCTURES))
def test_every_required_field_has_a_question_and_no_computed_field_is_asked(doc_id):
    fields = STRUCTURES[doc_id]["fields"]
    required = {f["key"] for f in fields if f["required"] and not f.get("computed")}
    computed = {f["key"] for f in fields if f.get("computed")}
    covered = {key for _, q_fields in QUESTIONS[doc_id] for key in q_fields}

    assert required - covered == set()
    assert covered & computed == set()


@pytest.mark.parametrize(
    "start_date, term_months, expected",
    [
        ("01-01-2027", "11", "30-11-2027"),
        ("01-03-2027", "11", "31-01-2028"),  # across year end
        ("31-01-2027", "1", "27-02-2027"),  # month end into shorter month
        ("31-03-2027", "1", "29-04-2027"),  # 31st into 30-day month
        ("01-03-2023", "12", "29-02-2024"),  # ends on leap day
        ("01-03-2024", "12", "28-02-2025"),  # starts in leap year, ends in non-leap
        ("29-02-2024", "12", "27-02-2025"),  # starts on leap day
    ],
)
def test_calculate_end_date(start_date, term_months, expected):
    assert calculate_end_date(start_date, term_months) == expected


@pytest.mark.parametrize(
    "start_date, term_months",
    [
        ("January 2027", "11"),
        ("32-01-2027", "11"),
        ("01-01-2027", "0"),
        ("01-01-2027", "eleven"),
        ("", "11"),
    ],
)
def test_calculate_end_date_returns_none_when_unparseable(start_date, term_months):
    assert calculate_end_date(start_date, term_months) is None


@pytest.mark.parametrize("lang", ["en", "ta"])
@pytest.mark.parametrize("doc_id", list(STRUCTURES))
def test_every_question_and_field_has_i18n_wording(lang, doc_id):
    strings = json.loads(
        (Path(__file__).resolve().parent.parent / f"app/static/i18n/{lang}.json")
        .read_text(encoding="utf-8")
    )
    for question_id, fields in QUESTIONS[doc_id]:
        if len(fields) > 1:
            assert strings.get(f"ask_{question_id}"), f"missing ask_{question_id} in {lang}"
        for field_key in fields:
            assert strings.get(f"ask_{field_key}"), f"missing ask_{field_key} in {lang}"
