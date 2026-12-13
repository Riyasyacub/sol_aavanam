from app.sarvam_common import SpeechError


def start(client, document="rental", transcript="test"):
    body = {"language": "ta", "transcript": transcript}
    return client.post(f"/api/documents/{document}/session", json=body)


def test_starting_returns_the_values_and_the_first_question(client, model):
    model.reply = {"monthly_rent": "8000"}

    response = start(client, transcript="8000")

    body = response.json()
    assert response.status_code == 200
    assert body["values"] == {"monthly_rent": "8000"}
    assert body["check"] == []
    assert body["question"] == {"id": "money", "fields": ["advance_amount"]}
    assert body["session_id"]


def answer(client, session_id, **body):
    return client.post(f"/api/sessions/{session_id}/answer", json=body)


def test_an_answer_fills_the_asked_fields_and_moves_on(client, model):
    model.reply = {"monthly_rent": "8000"}
    session_id = start(client, transcript="8000").json()["session_id"]

    model.reply = {"advance_amount": "30000", "monthly_rent": "1"}
    body = answer(client, session_id, answer="30000").json()

    assert body["values"] == {"monthly_rent": "8000", "advance_amount": "30000"}
    assert body["question"] == {"id": "period", "fields": ["start_date", "term_months"]}


def test_skipping_leaves_the_fields_blank_and_moves_on(client, model):
    session_id = start(client).json()["session_id"]
    model.messages = None

    body = answer(client, session_id, skip=True).json()

    assert body["values"] == {}
    assert body["question"]["id"] == "period"
    assert model.messages is None  # nothing to extract, so no model call


def test_a_failed_answer_keeps_the_same_question_open(client, model):
    session_id = start(client).json()["session_id"]

    model.error = SpeechError("service_unavailable", 502)
    failed = answer(client, session_id, answer="first try")

    model.error = None
    model.reply = {"monthly_rent": "8000"}
    retried = answer(client, session_id, answer="second try").json()

    assert failed.status_code == 502
    assert failed.json() == {"error": "service_unavailable"}
    assert retried["values"] == {"monthly_rent": "8000"}
    assert retried["question"]["id"] == "period"
    assert "second try" in model.messages[1]["content"]


def test_an_unknown_session_is_not_found(client, model):
    response = answer(client, "no-such-session", answer="8000")

    assert response.status_code == 404
    assert response.json() == {"error": "unknown_session"}


def test_a_finished_session_is_removed_from_memory(client, model):
    session_id = start(client).json()["session_id"]
    for _ in range(5):
        body = answer(client, session_id, skip=True).json()

    assert body["question"] is None
    # Checked before any further request: reading a gone session leaves an empty entry.
    assert session_id not in client.app.state.flow.checkpointer.storage
    assert answer(client, session_id, skip=True).status_code == 404


def test_calculates_end_date_and_marks_it_for_review(client, model):
    model.reply = {
        "monthly_rent": "8000",
        "advance_amount": "30000",
        "owner_name": "Murugan",
        "tenant_name": "Selvam",
        "witness1_name": "Ravi",
        "witness2_name": "Kumar",
        "rent_due_day": "5",
        "notice_period_months": "2",
        "owner_address": "Chennai",
        "tenant_address": "Madurai",
        "tenant_contact": "9876543210",
        "property_address": "Adyar",
        "property_description": "2BHK",
        "agreement_date": "01-01-2027",
    }
    session_id = start(client, transcript="Murugan Selvam Ravi Kumar Chennai Madurai 9876543210 Adyar 2BHK 8000 30000 5 2 01-01-2027").json()["session_id"]

    model.reply = {"start_date": "01-03-2027", "term_months": "11"}
    body = answer(client, session_id, answer="01-03-2027 11").json()

    assert body["values"]["end_date"] == "31-01-2028"
    assert "end_date" in body["check"]
    assert body["question"] is None


def test_keeps_spoken_end_date_and_asks_if_uncomputable(client, model):
    model.reply = {
        "monthly_rent": "8000",
        "advance_amount": "30000",
        "start_date": "March 2027",
        "term_months": "11",
        "owner_name": "Murugan",
        "tenant_name": "Selvam",
        "witness1_name": "Ravi",
        "witness2_name": "Kumar",
        "rent_due_day": "5",
        "notice_period_months": "2",
        "owner_address": "Chennai",
        "tenant_address": "Madurai",
        "tenant_contact": "9876543210",
        "property_address": "Adyar",
        "property_description": "2BHK",
        "agreement_date": "01-01-2027",
    }
    body = start(client, transcript="...").json()

    assert "end_date" not in body["values"]
    assert body["question"] == {"id": "end_date", "fields": ["end_date"]}
