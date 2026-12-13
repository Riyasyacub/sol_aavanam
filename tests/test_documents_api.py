import pytest


@pytest.mark.parametrize(
    "extra", [{}, {"only": None}, {"only": ["start_date", "term_months"]}]
)
def test_accepts_no_list_or_known_fields(extract, extra):
    assert extract(**extra).status_code == 200


@pytest.mark.parametrize(
    "document, only",
    [
        ("rental", ["start_date", "nope"]),  # unknown key
        ("rental", []),
        ("sale", ["balance_amount"]),  # the app calculates it
        ("police", ["monthly_rent"]),  # another document's field
    ],
)
def test_rejects_fields_it_cannot_ask_for(extract, document, only):
    response = extract(document, only=only)

    assert response.status_code == 422
    assert response.json() == {"error": "unknown_field"}


def test_rejects_only_that_is_not_a_list(extract):
    assert extract(only="start_date").status_code == 422


def test_flags_a_name_that_was_not_spoken(extract, model):
    model.reply = {"owner_name": "Kumar", "monthly_rent": "8000"}

    response = extract(transcript="Murugan 8000")

    assert response.json()["check"] == ["owner_name"]
