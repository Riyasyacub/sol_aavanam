import asyncio

from evals.run_eval import load_cases, run, score_case
from app.documents import STRUCTURES


def test_offline_eval_suite_passes():
    assert asyncio.run(run(live=False)) == 0


def test_eval_cases_reference_valid_documents_and_fields():
    cases = load_cases()
    assert len(cases) >= 5

    for case in cases:
        doc_id = case["document_id"]
        assert doc_id in STRUCTURES
        valid_keys = {f["key"] for f in STRUCTURES[doc_id]["fields"]}
        for key in case.get("expected_values", {}):
            assert key in valid_keys, f"{case['id']}: unknown field {key}"


def test_score_case_passes_formal_first_person_and_resolved_date():
    case = {
        "id": "petition_sample",
        "document_id": "petition",
        "expected_values": {"petition_date": "13-12-2026"},
        "non_empty_fields": ["grievance_description"],
        "forbidden_substrings": {"grievance_description": ["பக்கத்துல", "மனுதாரர்"]},
    }
    actual = {
        "petition_date": "13-12-2026",
        "grievance_description": "எனது இல்லத்திற்கு அருகிலுள்ள பள்ளிக்கு அருகில் கடை அமைந்துள்ளது.",
    }

    result = score_case(case, actual)
    assert result["passed"] is True
    assert result["failures"] == []


def test_score_case_catches_colloquial_and_third_person_regressions():
    case = {
        "id": "petition_sample",
        "document_id": "petition",
        "expected_values": {"petition_date": "13-12-2026"},
        "non_empty_fields": ["grievance_description"],
        "forbidden_substrings": {"grievance_description": ["பக்கத்துல", "மனுதாரர்"]},
    }
    actual = {
        "petition_date": "today",
        "grievance_description": "மனுதாரர் வீட்டு பக்கத்துல கடை இருக்கு.",
    }

    result = score_case(case, actual)
    assert result["passed"] is False
    assert len(result["failures"]) == 3
