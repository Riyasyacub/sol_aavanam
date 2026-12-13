import os

# Set before the app is imported: tests must never reach Sarvam.
os.environ["SARVAM_API_KEY"] = ""

import json

import pytest
from fastapi.testclient import TestClient

from app import extraction
from app.main import app


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


class FakeModel:
    """Stands in for the Sarvam chat model: set `reply`, then read `messages`."""

    def __init__(self):
        self.reply = {}
        self.messages = None
        self.error = None

    async def chat(self, client, messages, failure_code, json_output=False):
        self.messages = messages
        if self.error:
            raise self.error
        return json.dumps(self.reply, ensure_ascii=False)


@pytest.fixture
def model(monkeypatch):
    fake = FakeModel()
    monkeypatch.setattr(extraction, "chat", fake.chat)
    return fake


@pytest.fixture
def extract(client, model):
    def post(document="rental", transcript="test", **extra):
        body = {"language": "ta", "transcript": transcript, **extra}
        return client.post(f"/api/documents/{document}/extract", json=body)

    return post
