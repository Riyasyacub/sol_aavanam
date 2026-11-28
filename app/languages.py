"""Supported languages, read from the same list the browser uses."""
import json
from pathlib import Path

MANIFEST = Path(__file__).parent / "static" / "i18n" / "languages.json"


def load_speech_codes() -> dict[str, str]:
    """Map our language codes to speech codes, e.g. {"ta": "ta-IN"}."""
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    return {item["code"]: item["speechCode"] for item in data["languages"]}


SPEECH_CODES = load_speech_codes()
