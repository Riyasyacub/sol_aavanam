"""HTTP endpoint that turns one recording into text."""
import io
import wave
from typing import Annotated

from fastapi import APIRouter, File, Form, Request, UploadFile
from fastapi.responses import JSONResponse

from app import sarvam
from app.languages import SPEECH_CODES
from app.sarvam_common import SpeechError

# The browser records at most 10 minutes of 16 kHz mono WAV (about 19.2 MB).
MAX_RECORDING_BYTES = 21 * 1024 * 1024

router = APIRouter(prefix="/api")


def _error(code: str, http_status: int) -> JSONResponse:
    return JSONResponse({"error": code}, status_code=http_status)


def _wav_seconds(audio: bytes) -> float | None:
    """Length of the recording, or None if it is not a usable WAV file."""
    try:
        with wave.open(io.BytesIO(audio)) as wav:
            seconds = wav.getnframes() / wav.getframerate()
    except (wave.Error, EOFError, ZeroDivisionError):
        return None
    return seconds if seconds > 0 else None


@router.post("/transcribe")
async def transcribe_recording(
    request: Request,
    file: Annotated[UploadFile, File()],
    language: Annotated[str, Form()],
):
    speech_code = SPEECH_CODES.get(language)
    if speech_code is None:
        return _error("bad_language", 422)

    audio = await file.read(MAX_RECORDING_BYTES + 1)
    if len(audio) > MAX_RECORDING_BYTES:
        return _error("clip_too_large", 413)
    seconds = _wav_seconds(audio)
    if seconds is None:
        return _error("bad_audio", 422)

    try:
        text = await sarvam.transcribe(
            request.app.state.http, audio, seconds, language, speech_code
        )
    except SpeechError as error:
        return _error(error.code, error.http_status)
    return {"text": text, "language": language}
