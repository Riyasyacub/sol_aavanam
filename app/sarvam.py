"""Speech-to-text. One recording goes to Sarvam as one piece of audio."""
import json
import logging

import httpx

from app.config import settings
from app.sarvam_batch import transcribe_long
from app.sarvam_common import SpeechError, job_parameters, to_speech_error

log = logging.getLogger("uvicorn.error")

STT_URL = "https://api.sarvam.ai/speech-to-text"
# The quick route accepts at most 30 seconds. Longer audio uses a batch job.
QUICK_LIMIT_SECONDS = 29
TIMEOUT = httpx.Timeout(45.0, connect=10.0)


async def _transcribe_quick(
    client: httpx.AsyncClient, audio: bytes, language: str, speech_code: str
) -> str:
    form = job_parameters(language, speech_code)
    if "keyterms" in form:  # form fields need the list as a JSON string
        form["keyterms"] = json.dumps(form["keyterms"], ensure_ascii=False)
    try:
        response = await client.post(
            STT_URL,
            headers={"api-subscription-key": settings.sarvam_api_key},
            data=form,
            files={"file": ("speech.wav", audio, "audio/wav")},
            timeout=TIMEOUT,
        )
    except httpx.HTTPError as error:
        log.warning("Sarvam request failed: %s", error.__class__.__name__)
        raise SpeechError("service_unavailable", 502) from error

    if response.status_code != 200:
        raise to_speech_error(response)
    try:
        return str(response.json()["transcript"]).strip()
    except (ValueError, KeyError, TypeError) as error:
        log.warning("Sarvam sent an unexpected response")
        raise SpeechError("service_unavailable", 502) from error


async def transcribe(
    client: httpx.AsyncClient,
    audio: bytes,
    seconds: float,
    language: str,
    speech_code: str,
) -> str:
    """Return the text spoken in one complete WAV recording."""
    if not settings.sarvam_key_set:
        raise SpeechError("key_not_set", 503)
    if seconds <= QUICK_LIMIT_SECONDS:
        return await _transcribe_quick(client, audio, language, speech_code)
    return await transcribe_long(client, audio, language, speech_code)
