"""HTTP endpoints for document formats and filling them in."""
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel

from app import db, documents
from app.docx_export import DocxExportRequest, build_docx, safe_filename
from app.extraction import extract_and_check
from app.grounding import source_sentences
from app.sarvam_common import SpeechError
from app.templates_api import validate_custom_structure
from app.typists_api import current_typist, get_db_path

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


class UseDocRequest(BaseModel):
    client_doc_id: str


@router.get("")
def list_documents(language: str, request: Request):
    if language not in documents.WORDING:
        return _error("bad_language", 422)
    uses = db.list_builtin_uses(get_db_path(request))
    return [
        {**item, "uses_count": uses.get(item["id"], 0)}
        for item in documents.list_documents(language)
    ]


@router.post("/{document_id}/use")
def record_builtin_use(document_id: str, body: UseDocRequest, request: Request):
    if document_id not in documents.STRUCTURES:
        return _error("unknown_document", 404)
    return db.record_builtin_usage(get_db_path(request), document_id, body.client_doc_id)


@router.post("/export/docx")
def export_docx(body: DocxExportRequest):
    content = build_docx(body)
    filename = safe_filename(body.title)
    return Response(
        content=content,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/{document_id}")
def get_template(document_id: str, language: str, request: Request):
    if language not in documents.WORDING:
        return _error("bad_language", 422)
    if document_id.startswith("custom_"):
        typist = current_typist(request)
        viewer_id = typist["id"] if typist else None
        found = db.get_template_for_viewer(get_db_path(request), document_id, viewer_id)
        if not found:
            return _error("unknown_document", 404)
        return found
    if document_id not in documents.STRUCTURES:
        return _error("unknown_document", 404)
    return documents.build_template(document_id, language)


@router.post("/{document_id}/extract")
async def extract(document_id: str, body: ExtractRequest, request: Request):
    if document_id.startswith("custom_"):
        typist = current_typist(request)
        viewer_id = typist["id"] if typist else None
        db_tpl = db.get_template_for_viewer(get_db_path(request), document_id, viewer_id)
        raw_tpl = db_tpl if db_tpl is not None else body.template
        if raw_tpl is None:
            return _error("unknown_document", 404)
        try:
            structure = validate_custom_structure(raw_tpl)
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
