"""Text-to-speech synthesis through Sarvam AI's Bulbul API."""
import logging
import re

import httpx

from app.config import settings
from app.sarvam_common import SpeechError, to_speech_error

log = logging.getLogger("uvicorn.error")

TTS_URL = "https://api.sarvam.ai/text-to-speech"
TTS_MODEL = "bulbul:v3"
TTS_SPEAKER = "shubh"
TTS_SAMPLE_RATE = 22050
MAX_TTS_CHARS = 12_000
MAX_CHUNK_CHARS = 2_400
TIMEOUT = httpx.Timeout(45.0, connect=10.0)


def split_for_tts(text: str, max_chars: int = MAX_CHUNK_CHARS) -> list[str]:
    """Split text into chunks at natural boundaries, each within `max_chars`."""
    cleaned = re.sub(r"\n{3,}", "\n\n", text.strip())
    if not cleaned:
        return []
    chunks: list[str] = []
    remaining = cleaned
    while len(remaining) > max_chars:
        window = remaining[:max_chars]
        cut = max(
            window.rfind("\n"),
            window.rfind(". "),
            window.rfind("। "),
            window.rfind(" "),
        )
        if cut < max_chars // 3:
            cut = max_chars
        part = remaining[:cut].strip()
        if part:
            chunks.append(part)
        remaining = remaining[cut:].strip()
    if remaining:
        chunks.append(remaining)
    return chunks


async def synthesize_chunks(
    client: httpx.AsyncClient,
    text: str,
    speech_code: str,
) -> list[str]:
    """Return base64 WAV audio segments for `text` in `speech_code`."""
    if not settings.sarvam_key_set:
        raise SpeechError("key_not_set", 503)

    chunks = split_for_tts(text)
    if not chunks:
        raise SpeechError("empty_transcript", 422)

    audios: list[str] = []
    for chunk in chunks:
        try:
            response = await client.post(
                TTS_URL,
                headers={
                    "api-subscription-key": settings.sarvam_api_key,
                    "Content-Type": "application/json",
                },
                json={
                    "text": chunk,
                    "target_language_code": speech_code,
                    "model": TTS_MODEL,
                    "speaker": TTS_SPEAKER,
                    "pace": 1.0,
                    "speech_sample_rate": TTS_SAMPLE_RATE,
                    "output_audio_codec": "wav",
                },
                timeout=TIMEOUT,
            )
        except httpx.HTTPError as error:
            log.warning("Sarvam TTS request failed: %s", error.__class__.__name__)
            raise SpeechError("service_unavailable", 502) from error

        if response.status_code != 200:
            err = to_speech_error(response)
            if err.code == "bad_audio":
                raise SpeechError("tts_failed", 422)
            raise err
        try:
            encoded = str(response.json()["audios"][0])
        except (ValueError, KeyError, IndexError, TypeError) as error:
            log.warning("Sarvam TTS sent an unexpected response")
            raise SpeechError("service_unavailable", 502) from error
        audios.append(encoded)
    return audios
