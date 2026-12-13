"""Tests for typist auth, private/public custom template DB, and usage credits."""
from fastapi.testclient import TestClient

from app.main import app


def _sample_template(tpl_id: str = "custom_rental1", name: str = "Shop Bonafide") -> dict:
    return {
        "id": tpl_id,
        "language": "ta",
        "name": name,
        "legal": False,
        "optionalClauses": {},
        "fields": [
            {
                "key": "student_name",
                "label": "Student name",
                "localLabel": "Student name",
                "type": "name",
                "required": True,
                "hint": "Student name",
            }
        ],
        "blocks": [
            {"type": "title", "text": f"{tpl_id}.title"},
            {"type": "p", "text": "p1"},
        ],
        "text": {
            f"{tpl_id}.title": name,
            "common.subject": "பொருள்",
            "p1": "This certifies {student_name}.",
        },
    }


def test_typist_auth_private_public_visibility_and_credits(tmp_path):
    app.state.db_path = str(tmp_path / "test.db")

    typist_client = TestClient(app)
    guest_client = TestClient(app)

    # Register typist
    reg = typist_client.post(
        "/api/typists/register",
        json={"username": "murugan1", "shop_name": "Murugan Typing", "password": "secret123"},
    )
    assert reg.status_code == 200
    assert reg.json()["typist"]["credits"] == 0

    # Save private template
    priv_tpl = _sample_template("custom_priv1", "Private Notice")
    saved = typist_client.post(
        "/api/custom-templates",
        json={"template": priv_tpl, "visibility": "private"},
    )
    assert saved.status_code == 200
    assert saved.json()["visibility"] == "private"

    # Owner sees private template; guest does NOT
    assert len(typist_client.get("/api/custom-templates?language=ta").json()) == 1
    assert guest_client.get("/api/custom-templates?language=ta").json() == []
    assert guest_client.get("/api/documents/custom_priv1?language=ta").status_code == 404

    # Guest cannot toggle ownership or delete
    assert (
        guest_client.patch("/api/custom-templates/custom_priv1", json={"visibility": "public"}).status_code
        == 401
    )

    # Owner flips template to public
    pub = typist_client.patch(
        "/api/custom-templates/custom_priv1",
        json={"visibility": "public"},
    )
    assert pub.status_code == 200
    assert pub.json()["visibility"] == "public"

    # Now guest can list and fetch the public template
    guest_list = guest_client.get("/api/custom-templates?language=ta").json()
    assert len(guest_list) == 1
    assert guest_list[0]["shop_name"] == "Murugan Typing"
    assert guest_client.get("/api/documents/custom_priv1?language=ta").status_code == 200

    # Owner using their own template gets 0 credits (no self-farming)
    self_use = typist_client.post(
        "/api/custom-templates/custom_priv1/use",
        json={"client_doc_id": "doc-self-1"},
    )
    assert self_use.json()["awarded"] == 0

    # Guest using public template awards +1 credit once per client_doc_id
    first_use = guest_client.post(
        "/api/custom-templates/custom_priv1/use",
        json={"client_doc_id": "doc-guest-1"},
    )
    assert first_use.json() == {"awarded": 1, "uses_count": 1}

    dup_use = guest_client.post(
        "/api/custom-templates/custom_priv1/use",
        json={"client_doc_id": "doc-guest-1"},
    )
    assert dup_use.json()["awarded"] == 0

    # Different document awards another credit
    second_use = guest_client.post(
        "/api/custom-templates/custom_priv1/use",
        json={"client_doc_id": "doc-guest-2"},
    )
    assert second_use.json() == {"awarded": 1, "uses_count": 2}

    me = typist_client.get("/api/typists/me").json()
    assert me["typist"]["credits"] == 2
    assert me["templates"][0]["uses_count"] == 2


def test_templates_index_page_serves_html():
    client = TestClient(app)
    res = client.get("/templates")
    assert res.status_code == 200
    assert "Template Library" in res.text


def test_builtin_usage_count_increments_once_per_doc(tmp_path):
    app.state.db_path = str(tmp_path / "builtin_uses.db")
    client = TestClient(app)
    assert client.post("/api/documents/rental/use", json={"client_doc_id": "d1"}).json()["uses_count"] == 1
    assert client.post("/api/documents/rental/use", json={"client_doc_id": "d1"}).json()["uses_count"] == 1
    assert client.post("/api/documents/rental/use", json={"client_doc_id": "d2"}).json()["uses_count"] == 2
    items = client.get("/api/documents?language=ta").json()
    rental = next(i for i in items if i["id"] == "rental")
    assert rental["uses_count"] == 2
