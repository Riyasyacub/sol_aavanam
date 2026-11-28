"""The five document formats and their wording in each language.

structure.json is the shared format, taken from the Tamil samples.
<language>.json holds only the wording. No model writes the fixed text.
"""
import json
from pathlib import Path

from app.languages import SPEECH_CODES

FOLDER = Path(__file__).parent / "doc_templates"


def _read(name: str):
    return json.loads((FOLDER / name).read_text(encoding="utf-8"))


STRUCTURES = {item["id"]: item for item in _read("structure.json")}
WORDING = {code: _read(f"{code}.json") for code in SPEECH_CODES}


def list_documents(language: str) -> list[dict]:
    text = WORDING[language]["text"]
    return [
        {"id": doc["id"], "name": doc["name"], "localName": text[f"{doc['id']}.title"]}
        for doc in STRUCTURES.values()
    ]


def build_template(document_id: str, language: str) -> dict:
    """Everything the browser needs to show one document in one language."""
    structure = STRUCTURES[document_id]
    wording = WORDING[language]
    labels = wording["labels"]
    fields = [
        {
            "key": field["key"],
            "label": field["label"],
            "localLabel": labels[field["key"]],
            "type": field["type"],
            "required": field["required"],
            "computed": field.get("computed"),
        }
        for field in structure["fields"]
    ]
    return {
        "id": document_id,
        "language": language,
        "name": structure["name"],
        "legal": structure["legal"],
        "optionalClauses": structure.get("optionalClauses", {}),
        "fields": fields,
        "blocks": structure["blocks"],
        "text": {**wording["text"], "common.subject": labels["subject"]},
    }
