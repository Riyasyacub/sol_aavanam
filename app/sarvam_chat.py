"""One request to Sarvam's chat model, shared by extraction and correction."""
import logging

import httpx

from app.config import settings
from app.sarvam_common import SpeechError, to_speech_error

log = logging.getLogger("uvicorn.error")

CHAT_URL = "https://api.sarvam.ai/v1/chat/completions"
CHAT_MODEL = "sarvam-105b"
MAX_OUTPUT_TOKENS = 4096
TIMEOUT = httpx.Timeout(90.0, connect=10.0)


async def chat(
    client: httpx.AsyncClient,
    messages: list[dict],
    failure_code: str,
    json_output: bool = False,
) -> str:
    """Return the model's reply, or raise SpeechError."""
    if not settings.sarvam_key_set:
        raise SpeechError("key_not_set", 503)
    body = {
        "model": CHAT_MODEL,
        "messages": messages,
        "temperature": 0,
        "max_tokens": MAX_OUTPUT_TOKENS,
        # In testing, reasoning was slow and often used up the output limit.
        "reasoning_effort": None,
    }
    if json_output:
        body["response_format"] = {"type": "json_object"}
    try:
        response = await client.post(
            CHAT_URL,
            headers={"api-subscription-key": settings.sarvam_api_key},
            json=body,
            timeout=TIMEOUT,
        )
    except httpx.HTTPError as error:
        log.warning("Sarvam chat request failed: %s", error.__class__.__name__)
        raise SpeechError("service_unavailable", 502) from error

    if response.status_code == 402:
        raise SpeechError("no_credits", 502)
    if response.status_code != 200:
        error = to_speech_error(response)
        if error.code == "bad_audio":  # that message is only right for audio
            error = SpeechError(failure_code, 502)
        raise error
    try:
        choice = response.json()["choices"][0]
        if choice["finish_reason"] == "length":
            raise ValueError("output was cut off")
        content = choice["message"]["content"]
        if not isinstance(content, str):
            raise ValueError("no text in the reply")
        return content
    except (ValueError, KeyError, IndexError, TypeError) as error:
        log.warning("Could not read the model's answer: %s", error.__class__.__name__)
        raise SpeechError(failure_code, 502) from error
