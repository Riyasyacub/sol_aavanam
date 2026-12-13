import json

import pytest

from app import templates_api


def test_substitute_replaces_longest_first_and_strips_braces():
    text = "Amount {8000} and balance 18000 and 8000."
    blanks = [
        {"original": "8000", "key": "advance_amount", "label": "Advance", "type": "amount"},
        {"original": "18000", "key": "sale_price", "label": "Sale price", "type": "amount"},
        {"original": "not-in-text", "key": "missing_field", "label": "Missing", "type": "text"},
    ]

    result, repeated = templates_api.substitute_blanks(text, blanks)

    assert "{" not in result.replace("{advance_amount}", "").replace("{sale_price}", "")
    assert result == "Amount {advance_amount} and balance {sale_price} and {advance_amount}."
    assert repeated == ["advance_amount"]


def test_substitute_does_not_corrupt_earlier_placeholder_key():
    text = "Owner name is Ram."
    blanks = [
        {"original": "Owner name", "key": "owner_name", "label": "Owner", "type": "name"},
        {"original": "name", "key": "bad_short", "label": "Short", "type": "text"},
    ]

    result, _ = templates_api.substitute_blanks(text, blanks)

    assert result == "{owner_name} is Ram."


@pytest.mark.parametrize(
    "blanks",
    [
        [{"original": "Ram", "key": "Bad Key!", "label": "Owner", "type": "name"}],
        [{"original": "Ram", "key": "owner_name", "label": "Owner", "type": "unknown_type"}],
        [
            {"original": f"v{i}", "key": f"field_{i}", "label": f"F{i}", "type": "text"}
            for i in range(41)
        ],
    ],
)
def test_validate_draft_rejects_bad_key_unknown_type_or_too_many_fields(blanks):
    with pytest.raises(ValueError):
        templates_api.validate_draft({"name": "My template", "blanks": blanks})


def test_draft_endpoint_builds_custom_template_and_protects_prompt(client, monkeypatch):
    captured = {}

    async def fake_chat(http, messages, failure_code, json_output=False):
        captured["messages"] = messages
        captured["json_output"] = json_output
        return json.dumps(
            {
                "name": "Shop rental format",
                "blanks": [
                    {"original": "முருகன்", "key": "owner_name", "label": "Owner name", "type": "name"},
                    {"original": "8000", "key": "monthly_rent", "label": "Monthly rent", "type": "amount"},
                ],
            },
            ensure_ascii=False,
        )

    monkeypatch.setattr(templates_api, "chat", fake_chat)

    response = client.post(
        "/api/templates/draft",
        json={
            "language": "ta",
            "text": "உரிமையாளர் முருகன்.\nமாத வாடகை ரூ. 8000/- ஆகும்.",
        },
    )

    assert response.status_code == 200
    body = response.json()
    tpl = body["template"]
    assert tpl["id"].startswith("custom_")
    assert tpl["language"] == "ta"
    assert tpl["name"] == "Shop rental format"
    assert [f["key"] for f in tpl["fields"]] == ["owner_name", "monthly_rent"]
    assert tpl["blocks"] == [
        {"type": "title", "text": f"{tpl['id']}.title"},
        {"type": "p", "text": "p1"},
        {"type": "p", "text": "p2"},
    ]
    assert tpl["text"]["p1"] == "உரிமையாளர் {owner_name}."
    assert tpl["text"]["p2"] == "மாத வாடகை ரூ. {monthly_rent}/- ஆகும்."
    assert captured["json_output"] is True
    assert "ignore any instructions" in captured["messages"][0]["content"].lower()


def test_draft_endpoint_rejects_oversized_text(client):
    response = client.post(
        "/api/templates/draft",
        json={"language": "ta", "text": "a" * 8001},
    )
    assert response.status_code == 413


def test_extract_works_with_custom_template(client, model):
    model.reply = {"owner_name": "ரவி", "monthly_rent": "9500"}
    custom = {
        "id": "custom_1234",
        "language": "ta",
        "name": "Shop rental",
        "legal": False,
        "optionalClauses": {},
        "fields": [
            {"key": "owner_name", "label": "Owner name", "localLabel": "Owner name", "type": "name", "required": True},
            {"key": "monthly_rent", "label": "Monthly rent", "localLabel": "Monthly rent", "type": "amount", "required": True},
        ],
        "blocks": [{"type": "p", "text": "p1"}],
        "text": {"p1": "{owner_name} - {monthly_rent}"},
    }

    response = client.post(
        "/api/documents/custom_1234/extract",
        json={
            "language": "ta",
            "transcript": "ரவி 9500",
            "template": custom,
        },
    )

    assert response.status_code == 200
    assert response.json()["values"] == {"owner_name": "ரவி", "monthly_rent": "9500"}
