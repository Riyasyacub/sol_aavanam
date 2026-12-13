"""POST /api/templates/recommend: find a template from what the user says."""
import json
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import templates_api
from app.main import app
from app.sarvam_common import SpeechError

URL = "/api/templates/recommend"


@pytest.fixture
def finder(client, model, monkeypatch, tmp_path):
    """A client on an empty database, with the finder's model faked."""
    monkeypatch.setattr(templates_api, "chat", model.chat)
    monkeypatch.setattr(app.state, "db_path", str(tmp_path / "test.db"))
    model.reply = {"recommended_id": "police", "alternatives": [], "reason": "Theft."}

    def post(query="my bike was stolen", **extra):
        body = {"language": "ta", "query": query, **extra}
        return client.post(URL, json=body)

    return post


def test_returns_the_template_the_model_picks(finder, model):
    response = finder()

    assert response.status_code == 200
    body = response.json()
    assert body["recommended"]["id"] == "police"
    assert body["reason"] == "Theft."
    assert "my bike was stolen" in model.messages[-1]["content"]


def test_an_id_the_model_invents_is_not_recommended(finder, model):
    model.reply = {
        "recommended_id": "passport",
        "alternatives": ["visa", "police", "police", "rental", "sale"],
        "reason": "",
    }

    body = finder().json()

    assert body["recommended"] is None
    assert [a["id"] for a in body["alternatives"]] == ["police", "rental"]


@pytest.mark.parametrize("alternatives", [5, True, "police"])
def test_alternatives_that_are_not_a_list_are_ignored(finder, model, alternatives):
    model.reply = {"recommended_id": "police", "alternatives": alternatives}

    response = finder()

    assert response.status_code == 200
    assert response.json()["alternatives"] == []


def test_another_typists_private_template_is_not_offered(finder, model):
    owner = TestClient(app)
    owner.post(
        "/api/typists/register",
        json={"username": "murugan1", "shop_name": "Murugan", "password": "secret123"},
    )
    template = {
        "id": "custom_secret1",
        "language": "ta",
        "name": "Private notice",
        "legal": False,
        "optionalClauses": {},
        "fields": [
            {"key": "who", "label": "Who", "localLabel": "Who", "type": "name",
             "required": True, "hint": "Who"}
        ],
        "blocks": [
            {"type": "title", "text": "custom_secret1.title"},
            {"type": "p", "text": "p1"},
        ],
        "text": {
            "custom_secret1.title": "Private notice",
            "common.subject": "பொருள்",
            "p1": "For {who}.",
        },
    }
    saved = owner.post(
        "/api/custom-templates",
        json={"template": template, "visibility": "private"},
    )
    assert saved.status_code == 200

    finder()

    assert "custom_secret1" not in model.messages[-1]["content"]


def test_a_template_saved_in_the_browser_can_be_recommended(finder, model):
    model.reply = {"recommended_id": "custom_local1"}

    body = finder(
        local_summaries=[{"id": "custom_local1", "name": "Leave letter", "fields": ["Name"]}]
    ).json()

    assert body["recommended"]["id"] == "custom_local1"


@pytest.mark.parametrize(
    "extra, status, code",
    [
        ({"query": "   "}, 422, "empty_transcript"),
        ({"query": "a" * 1501}, 413, "transcript_too_long"),
        ({"language": "xx"}, 422, "bad_language"),
    ],
)
def test_bad_requests_never_reach_the_model(finder, model, extra, status, code):
    response = finder(**extra)

    assert response.status_code == status
    assert response.json() == {"error": code}
    assert model.messages is None


def test_a_model_failure_is_reported(finder, model):
    model.error = SpeechError("service_unavailable", 502)

    response = finder()

    assert response.status_code == 502
    assert response.json() == {"error": "service_unavailable"}


def test_the_finder_panel_has_its_words_in_every_screen_language():
    static = Path(__file__).parent.parent / "app" / "static"
    html = (static / "index.html").read_text(encoding="utf-8")
    panel = html[html.index('id="help-choose-btn"'):html.index('id="choose-type-note"')]
    # The rest are set from templates.js while the panel is in use.
    keys = set(re.findall(r'data-i18n="([^"]+)"', panel)) - {
        "browseTemplates", "addCustomTemplate"
    }
    keys |= {"helpChooseNoMatch", "filterOfficial", "filterCommunity", "visibilityPrivate"}

    missing = {}
    for code in ("en", "ta", "te", "hi", "kn"):
        words = json.loads((static / "i18n" / f"{code}.json").read_text(encoding="utf-8"))
        if absent := sorted(keys - words.keys()):
            missing[code] = absent

    assert missing == {}
