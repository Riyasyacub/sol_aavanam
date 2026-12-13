import asyncio

from app import sarvam_batch
from app.grounding import needs_check, source_sentences


def test_long_text_is_flagged_when_rephrased_even_with_digits():
    transcript = "என் வண்டி TN-58-AB-1234 காணாம போச்சு."
    formal = "எனது இருசக்கர வாகனம் (TN-58-AB-1234) திருடு போயுள்ளது."

    assert needs_check(formal, "long", transcript) is True
    assert needs_check("என் வண்டி TN-58-AB-1234 காணாம போச்சு.", "long", transcript) is False


def test_source_sentences_matches_each_field_to_its_sentence():
    transcript = (
        "என் பெயர் முருகன். "
        "மாத வாடகை 8000 ரூபாய். "
        "என் வீட்டு பக்கத்துல இருக்க ஸ்கூல் பக்கத்துல கடை இருக்கு."
    )
    values = {
        "owner_name": "முருகன்",
        "monthly_rent": "8000",
        "grievance_description": "எனது இல்லத்திற்கு அருகிலுள்ள பள்ளிக்கு அருகில் கடை அமைந்துள்ளது.",
    }
    types = {
        "owner_name": "name",
        "monthly_rent": "amount",
        "grievance_description": "long",
    }

    sources = source_sentences(values, types, transcript)

    assert sources["owner_name"] == "என் பெயர் முருகன்."
    assert sources["monthly_rent"] == "மாத வாடகை 8000 ரூபாய்."
    assert "ஸ்கூல்" in sources["grievance_description"]


def test_extract_endpoint_returns_sources(extract, model):
    model.reply = {"owner_name": "முருகன்", "monthly_rent": "8000"}

    response = extract(transcript="என் பெயர் முருகன். மாத வாடகை 8000 ரூபாய்.")

    body = response.json()
    assert response.status_code == 200
    assert body["sources"] == {
        "owner_name": "என் பெயர் முருகன்.",
        "monthly_rent": "மாத வாடகை 8000 ரூபாய்.",
    }


def test_batch_polling_uses_exponential_backoff(monkeypatch):
    sleeps = []
    calls = 0

    async def fake_sleep(seconds):
        sleeps.append(seconds)

    async def fake_api(client, method, path, body=None):
        nonlocal calls
        calls += 1
        if calls < 5:
            return {"job_state": "Running"}
        return {
            "job_state": "Completed",
            "job_details": [{"state": "Success", "outputs": [{"file_name": "out.json"}]}],
        }

    monkeypatch.setattr(sarvam_batch.asyncio, "sleep", fake_sleep)
    monkeypatch.setattr(sarvam_batch, "_api", fake_api)

    filename = asyncio.run(sarvam_batch._wait_for_result(None, "job-1"))

    assert filename == "out.json"
    assert sleeps == [4, 6, 9, 13.5, 15]
