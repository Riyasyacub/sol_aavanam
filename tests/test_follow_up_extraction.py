import re


def asked_fields(model):
    """The field keys listed in the prompt the model was given."""
    prompt = model.messages[0]["content"]
    return set(re.findall(r"^- (\w+) \(", prompt, re.MULTILINE))


def test_asks_the_model_only_for_the_listed_fields(extract, model):
    extract(only=["start_date", "term_months"])

    assert asked_fields(model) == {"start_date", "term_months"}


def test_ignores_values_for_fields_that_were_not_asked(extract, model):
    model.reply = {"start_date": "01-01-2027", "monthly_rent": "9999"}

    response = extract(transcript="01-01-2027", only=["start_date"])

    assert response.json()["values"] == {"start_date": "01-01-2027"}


def test_tells_the_model_the_speaker_is_answering_a_follow_up(extract, model):
    extract(only=["start_date"])
    follow_up_prompt = model.messages[0]["content"]
    extract()
    full_prompt = model.messages[0]["content"]

    assert "follow-up question" in follow_up_prompt
    assert "follow-up question" not in full_prompt
