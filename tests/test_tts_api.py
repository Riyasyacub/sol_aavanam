"""Tests for Read Aloud (TTS) chunking and API route."""
from dataclasses import replace
from fastapi.testclient import TestClient

from app import tts
from app.main import app
from app.tts import split_for_tts


def test_split_for_tts_respects_max_chars_at_boundaries():
    text = ("First sentence in Tamil. " * 25) + "\n\n" + ("Second paragraph. " * 30)
    chunks = split_for_tts(text, max_chars=250)
    assert len(chunks) >= 4
    assert all(0 < len(c) <= 250 for c in chunks)


def test_tts_endpoint_rejects_bad_language_and_empty_text():
    client = TestClient(app)
    bad_lang = client.post("/api/speech/tts", json={"language": "zz", "text": "hello"})
    assert bad_lang.status_code == 422
    assert bad_lang.json()["error"] == "bad_language"

    empty = client.post("/api/speech/tts", json={"language": "ta", "text": "   "})
    assert empty.status_code == 422
    assert empty.json()["error"] == "empty_transcript"


def test_tts_endpoint_calls_sarvam_and_returns_wav_chunks(monkeypatch):
    captured = []

    class FakeResp:
        status_code = 200

        def json(self):
            return {"audios": ["UklGRg=="]}

    class FakeClient:
        async def post(self, url, **kwargs):
            captured.append((url, kwargs["json"]))
            return FakeResp()

    with TestClient(app) as client:
        app.state.http = FakeClient()
        monkeypatch.setattr(tts, "settings", replace(tts.settings, sarvam_api_key="test-key"))
        res = client.post(
            "/api/speech/tts",
            json={"language": "ta", "text": "வணக்கம். இது சோதனை."},
        )

    assert res.status_code == 200
    assert res.json() == {"format": "wav", "chunks": ["UklGRg=="]}
    assert captured[0][0] == "https://api.sarvam.ai/text-to-speech"
    assert captured[0][1]["target_language_code"] == "ta-IN"
    assert captured[0][1]["model"] == "bulbul:v3"
