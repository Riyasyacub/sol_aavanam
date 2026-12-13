"""HTTP endpoints for filling a document with follow-up questions."""
from uuid import uuid4

from fastapi import APIRouter, Request
from langgraph.types import Command
from pydantic import BaseModel

from app import documents
from app.documents_api import _error, transcript_problem
from app.sarvam_common import SpeechError

router = APIRouter(prefix="/api")


class StartRequest(BaseModel):
    language: str
    transcript: str


class AnswerRequest(BaseModel):
    answer: str = ""
    skip: bool = False


def _config(session_id: str) -> dict:
    return {"configurable": {"thread_id": session_id}}


async def _reply(flow, session_id: str, state: dict) -> dict:
    pauses = state.get("__interrupt__")
    if not pauses:  # finished: don't keep the person's details in memory
        await flow.checkpointer.adelete_thread(session_id)
    return {
        "session_id": session_id,
        "values": state["values"],
        "check": state["check"],
        "question": pauses[0].value if pauses else None,
    }


@router.post("/documents/{document_id}/session")
async def start(document_id: str, body: StartRequest, request: Request):
    if document_id not in documents.STRUCTURES:
        return _error("unknown_document", 404)
    if body.language not in documents.WORDING:
        return _error("bad_language", 422)
    transcript = body.transcript.strip()
    if problem := transcript_problem(transcript):
        return problem

    session_id = uuid4().hex
    first = {"document_id": document_id, "language": body.language, "transcript": transcript}
    flow = request.app.state.flow
    try:
        state = await flow.ainvoke(first, _config(session_id))
    except SpeechError as error:
        await flow.checkpointer.adelete_thread(session_id)
        return _error(error.code, error.http_status)
    return await _reply(flow, session_id, state)


@router.post("/sessions/{session_id}/answer")
async def answer(session_id: str, body: AnswerRequest, request: Request):
    text = body.answer.strip()
    if not body.skip and (problem := transcript_problem(text)):
        return problem
    flow = request.app.state.flow
    if not (await flow.aget_state(_config(session_id))).next:
        return _error("unknown_session", 404)
    reply = {"skip": True} if body.skip else {"answer": text}
    try:
        state = await flow.ainvoke(Command(resume=reply), _config(session_id))
    except SpeechError as error:
        return _error(error.code, error.http_status)
    if failure := state.get("failure"):
        return _error(failure["code"], failure["status"])
    return await _reply(flow, session_id, state)
