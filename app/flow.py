"""The document flow as a LangGraph graph: extract, then ask for what is missing.

The graph pauses at a follow-up question and resumes when the answer arrives.
Open sessions are held in this process's memory only.
"""
from typing import TypedDict

import httpx
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from app import documents
from app.extraction import extract_and_check
from app.follow_up import fill_end_date, next_question
from app.sarvam_common import SpeechError


class FlowState(TypedDict, total=False):
    document_id: str
    language: str
    transcript: str
    values: dict[str, str]
    check: list[str]
    asked: list[str]
    reply: dict  # {"answer": text} or {"skip": True}
    failure: dict | None  # why the last answer could not be read


def _question(state: FlowState) -> dict | None:
    return next_question(state["document_id"], state["values"], state["asked"])


def build_graph(client: httpx.AsyncClient):
    async def extract(state: FlowState) -> FlowState:
        structure = documents.STRUCTURES[state["document_id"]]
        values, check = await extract_and_check(
            client, structure, state["language"], state["transcript"]
        )
        values, check = fill_end_date(state["document_id"], values, check)
        return {"values": values, "check": check, "asked": []}

    # Kept free of model calls: LangGraph runs this node again when it resumes.
    def ask(state: FlowState) -> FlowState:
        return {"reply": interrupt(_question(state)), "failure": None}

    async def take_answer(state: FlowState) -> FlowState:
        question = _question(state)
        asked = state["asked"] + [question["id"]]
        if state["reply"].get("skip"):
            return {"asked": asked}
        structure = documents.STRUCTURES[state["document_id"]]
        try:
            values, check = await extract_and_check(
                client, structure, state["language"], state["reply"]["answer"],
                question["fields"],
            )
        except SpeechError as error:
            # Raising would leave the graph holding this answer, and a retry or
            # skip would be ignored. Returning re-opens the same question.
            return {"failure": {"code": error.code, "status": error.http_status}}
        merged_values = {**state["values"], **values}
        merged_check = state["check"] + [k for k in check if k not in state["check"]]
        merged_values, merged_check = fill_end_date(
            state["document_id"], merged_values, merged_check
        )
        return {
            "values": merged_values,
            "check": merged_check,
            "asked": asked,
        }

    def route(state: FlowState) -> str:
        return "ask" if _question(state) else END

    builder = StateGraph(FlowState)
    builder.add_node("extract", extract)
    builder.add_node("ask", ask)
    builder.add_edge(START, "extract")
    builder.add_conditional_edges("extract", route, ["ask", END])
    builder.add_node("take_answer", take_answer)
    builder.add_edge("ask", "take_answer")
    builder.add_conditional_edges("take_answer", route, ["ask", END])
    return builder.compile(checkpointer=InMemorySaver())
