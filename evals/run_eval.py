"""Evaluation suite for extraction, relative dates, formal tone, and personas.

Usage:
  .venv/bin/python -m evals.run_eval            # offline check (uses no Sarvam credits)
  .venv/bin/python -m evals.run_eval --live     # runs against Sarvam using SARVAM_API_KEY
"""
import argparse
import asyncio
from datetime import date
import json
from pathlib import Path

import httpx

from app.config import settings
from app.documents import STRUCTURES
from app.extraction import build_messages, extract_and_check
from app.follow_up import fill_end_date

CASES_PATH = Path(__file__).parent / "cases.json"


def load_cases(path: Path = CASES_PATH) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8"))


def score_case(case: dict, actual_values: dict[str, str]) -> dict:
    """Compare extracted values against expectations and tone/persona constraints."""
    failures: list[str] = []

    for key, expected in case.get("expected_values", {}).items():
        got = actual_values.get(key, "")
        if got != expected:
            failures.append(f"{key}: expected {expected!r}, got {got!r}")

    for key in case.get("non_empty_fields", []):
        if not str(actual_values.get(key, "")).strip():
            failures.append(f"{key}: expected non-empty value")

    for key, banned_list in case.get("forbidden_substrings", {}).items():
        text = str(actual_values.get(key, ""))
        for banned in banned_list:
            if banned in text:
                failures.append(f"{key}: contains forbidden colloquial/persona word {banned!r}")

    return {"id": case["id"], "passed": not failures, "failures": failures}


async def _evaluate_case_live(client: httpx.AsyncClient, case: dict) -> dict:
    structure = STRUCTURES[case["document_id"]]
    values, _ = await extract_and_check(
        client,
        structure,
        case["language"],
        case["transcript"],
        case.get("only"),
    )
    values, _ = fill_end_date(case["document_id"], values, [])
    return score_case(case, values)


def _evaluate_case_offline(case: dict) -> dict:
    structure = STRUCTURES[case["document_id"]]
    ref = date.fromisoformat(case["reference_date"])
    build_messages(
        structure,
        case["language"],
        case["transcript"],
        follow_up=bool(case.get("only")),
        today=ref,
    )
    values = dict(case["ideal_output"])
    values, _ = fill_end_date(case["document_id"], values, [])
    return score_case(case, values)


async def run(live: bool = False) -> int:
    cases = load_cases()
    if live:
        if not settings.sarvam_key_set:
            print("SARVAM_API_KEY is not set; pass no --live flag for offline checks.")
            return 2
        async with httpx.AsyncClient() as client:
            results = [await _evaluate_case_live(client, c) for c in cases]
    else:
        results = [_evaluate_case_offline(c) for c in cases]

    passed = sum(1 for r in results if r["passed"])
    for r in results:
        status = "PASS" if r["passed"] else "FAIL"
        print(f"[{status}] {r['id']}")
        for failure in r["failures"]:
            print(f"       - {failure}")
    print(f"\nScore: {passed}/{len(results)} passed ({'live' if live else 'offline'})")
    return 0 if passed == len(results) else 1


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Sol Aavanam extraction eval set.")
    parser.add_argument("--live", action="store_true", help="Call Sarvam API instead of offline check.")
    args = parser.parse_args()
    return asyncio.run(run(live=args.live))


if __name__ == "__main__":
    raise SystemExit(main())
