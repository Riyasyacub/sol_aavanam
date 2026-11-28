"""HTTP endpoints for document formats and filling them in."""
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app import documents
from app.extraction import extract_values
from app.grounding import found_as_words, needs_check, restore_compound
from app.sarvam_common import SpeechError

# A 10-minute dictation is well under this.
MAX_TRANSCRIPT_CHARS = 15_000

router = APIRouter(prefix="/api/documents")


class ExtractRequest(BaseModel):
    language: str
    transcript: str


def _error(code: str, http_status: int) -> JSONResponse:
    return JSONResponse({"error": code}, status_code=http_status)


@router.get("")
def list_documents(language: str):
    if language not in documents.WORDING:
        return _error("bad_language", 422)
    return documents.list_documents(language)


@router.get("/{document_id}")
def get_template(document_id: str, language: str):
    if document_id not in documents.STRUCTURES:
        return _error("unknown_document", 404)
    if language not in documents.WORDING:
        return _error("bad_language", 422)
    return documents.build_template(document_id, language)


@router.post("/{document_id}/extract")
async def extract(document_id: str, body: ExtractRequest, request: Request):
    structure = documents.STRUCTURES.get(document_id)
    if structure is None:
        return _error("unknown_document", 404)
    if body.language not in documents.WORDING:
        return _error("bad_language", 422)
    transcript = body.transcript.strip()
    if not transcript:
        return _error("empty_transcript", 422)
    if len(transcript) > MAX_TRANSCRIPT_CHARS:
        return _error("transcript_too_long", 413)

    try:
        values = await extract_values(
            request.app.state.http, structure, body.language, transcript
        )
    except SpeechError as error:
        return _error(error.code, error.http_status)

    types = {f["key"]: f["type"] for f in structure["fields"]}
    restored = []
    for key, value in values.items():
        values[key] = restore_compound(value, types[key], transcript)
        if values[key] != value:
            restored.append(key)
    places = {f["key"] for f in structure["fields"] if f.get("place")}

    def doubtful(key: str, value: str) -> bool:
        # A restored number is still shown to the user as one to check. So is
        # any address or place that differs from the spoken words, for
        # example because a grammatical ending was removed.
        if key in restored or needs_check(value, types[key], transcript):
            return True
        return key in places and not found_as_words(value, transcript)

    check = [k for k, v in values.items() if doubtful(k, v)]
    return {"values": values, "check": check}
