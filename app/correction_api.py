"""HTTP endpoint for the optional grammar correction."""
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.correction import correct_text
from app.documents_api import MAX_TRANSCRIPT_CHARS
from app.languages import SPEECH_CODES
from app.sarvam_common import SpeechError

router = APIRouter(prefix="/api")


class CorrectionRequest(BaseModel):
    language: str
    text: str


def _error(code: str, http_status: int) -> JSONResponse:
    return JSONResponse({"error": code}, status_code=http_status)


@router.post("/correct")
async def correct(body: CorrectionRequest, request: Request):
    text = body.text.strip()
    if body.language not in SPEECH_CODES:
        return _error("bad_language", 422)
    if not text:
        return _error("empty_transcript", 422)
    if len(text) > MAX_TRANSCRIPT_CHARS:
        return _error("transcript_too_long", 413)
    try:
        corrected, rejected = await correct_text(
            request.app.state.http, body.language, text
        )
    except SpeechError as error:
        return _error(error.code, error.http_status)
    return {"text": corrected, "rejected": rejected}
