"""HTTP endpoints for document formats and filling them in."""
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app import documents
from app.extraction import extract_and_check
from app.grounding import source_sentences
from app.sarvam_common import SpeechError
from app.templates_api import validate_custom_structure

# A 10-minute dictation is well under this.
MAX_TRANSCRIPT_CHARS = 15_000

router = APIRouter(prefix="/api/documents")


class ExtractRequest(BaseModel):
    language: str
    transcript: str
    # Set when the transcript answers a follow-up question about these fields.
    only: list[str] | None = None
    # Sent by the browser when extracting for a user-saved custom template.
    template: dict | None = None


def _error(code: str, http_status: int) -> JSONResponse:
    return JSONResponse({"error": code}, status_code=http_status)


def transcript_problem(transcript: str) -> JSONResponse | None:
    if not transcript:
        return _error("empty_transcript", 422)
    if len(transcript) > MAX_TRANSCRIPT_CHARS:
        return _error("transcript_too_long", 413)
    return None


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
    if document_id.startswith("custom_"):
        if body.template is None:
            return _error("unknown_document", 404)
        try:
            structure = validate_custom_structure(body.template)
        except ValueError:
            return _error("invalid_template", 422)
    else:
        structure = documents.STRUCTURES.get(document_id)
        if structure is None:
            return _error("unknown_document", 404)
    if body.language not in documents.WORDING:
        return _error("bad_language", 422)
    if body.only is not None:
        # Computed fields are left out: the app calculates them itself.
        askable = {f["key"] for f in structure["fields"] if not f.get("computed")}
        if not body.only or not askable.issuperset(body.only):
            return _error("unknown_field", 422)
    transcript = body.transcript.strip()
    if problem := transcript_problem(transcript):
        return problem

    try:
        values, check = await extract_and_check(
            request.app.state.http, structure, body.language, transcript, body.only
        )
    except SpeechError as error:
        return _error(error.code, error.http_status)
    types = {f["key"]: f["type"] for f in structure["fields"]}
    sources = source_sentences(values, types, transcript)
    return {"values": values, "check": check, "sources": sources}
