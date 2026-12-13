"""HTTP endpoint to read a rendered document aloud via text-to-speech."""
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.languages import SPEECH_CODES
from app.sarvam_common import SpeechError
from app.tts import MAX_TTS_CHARS, synthesize_chunks

router = APIRouter(prefix="/api/speech")


class TtsRequest(BaseModel):
    language: str
    text: str


@router.post("/tts")
async def read_aloud(body: TtsRequest, request: Request):
    speech_code = SPEECH_CODES.get(body.language)
    if not speech_code:
        return JSONResponse({"error": "bad_language"}, status_code=422)
    text = body.text.strip()
    if not text:
        return JSONResponse({"error": "empty_transcript"}, status_code=422)
    if len(text) > MAX_TTS_CHARS:
        return JSONResponse({"error": "tts_too_long"}, status_code=413)
    try:
        chunks = await synthesize_chunks(request.app.state.http, text, speech_code)
    except SpeechError as error:
        return JSONResponse({"error": error.code}, status_code=error.http_status)
    return {"format": "wav", "chunks": chunks}
