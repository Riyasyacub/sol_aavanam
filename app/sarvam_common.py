"""Settings and error handling shared by both Sarvam speech routes."""
import logging

import httpx

from app.vocabulary import KEYTERMS

log = logging.getLogger("uvicorn.error")

STT_MODEL = "saaras:v4"


class SpeechError(Exception):
    """A failure the user can be told about. `code` is translated by the UI."""

    def __init__(self, code: str, http_status: int):
        super().__init__(code)
        self.code = code
        self.http_status = http_status


def job_parameters(language: str, speech_code: str) -> dict:
    parameters = {
        "model": STT_MODEL,
        "language_code": speech_code,
        # Plain transcription. We run no separate grammar-correction step.
        "mode": "transcribe",
    }
    if KEYTERMS.get(language):
        parameters["keyterms"] = KEYTERMS[language]
    return parameters


def _upstream_error_code(response: httpx.Response) -> str:
    try:
        return str(response.json()["error"]["code"])
    except (ValueError, KeyError, TypeError):
        return ""


def to_speech_error(response: httpx.Response) -> SpeechError:
    upstream = _upstream_error_code(response)
    # Log the reason only. Never log the key, the audio or the transcript.
    log.warning("Sarvam returned %s %s", response.status_code, upstream)
    if "quota" in upstream:
        return SpeechError("no_credits", 502)
    if response.status_code in (401, 403):
        return SpeechError("key_rejected", 502)
    if response.status_code == 429:
        return SpeechError("rate_limited", 429)
    if response.status_code in (400, 413, 415, 422):
        return SpeechError("bad_audio", 422)
    return SpeechError("service_unavailable", 502)
