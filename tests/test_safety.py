from datetime import date

from app.config import Settings
from app.safety import RateLimiter, SpendingCap, valid_access_code


def test_rate_limiter_blocks_after_limit_within_minute():
    now = [100.0]
    limiter = RateLimiter(limit_per_minute=2, clock=lambda: now[0])

    assert limiter.allow("1.2.3.4") is True
    assert limiter.allow("1.2.3.4") is True
    assert limiter.allow("1.2.3.4") is False
    assert limiter.allow("5.6.7.8") is True  # separate client IP

    now[0] += 61.0
    assert limiter.allow("1.2.3.4") is True


def test_spending_cap_resets_on_new_day():
    day = [date(2026, 12, 13)]
    cap = SpendingCap(daily_cap_inr=1.0, today_fn=lambda: day[0])

    assert cap.can_spend() is True
    cap.record(0.6)
    assert cap.can_spend() is True
    cap.record(0.5)
    assert cap.can_spend() is False

    day[0] = date(2026, 12, 14)
    assert cap.can_spend() is True


def test_access_code_validation():
    assert valid_access_code("", None) is True
    assert valid_access_code("secret123", None) is False
    assert valid_access_code("secret123", "wrong") is False
    assert valid_access_code("secret123", "secret123") is True


def test_api_enforces_access_code_when_configured(client):
    client.app.state.settings = Settings(
        sarvam_api_key="",
        access_code="demo2026",
        rate_limit_per_minute=30,
        daily_spend_cap_inr=0.0,
    )

    status = client.get("/api/status")
    assert status.status_code == 200
    assert status.json()["access_code_required"] is True

    denied = client.get("/api/documents?language=ta")
    assert denied.status_code == 401
    assert denied.json() == {"error": "access_code_required"}

    allowed = client.get(
        "/api/documents?language=ta",
        headers={"X-Access-Code": "demo2026"},
    )
    assert allowed.status_code == 200


def test_api_enforces_rate_limit(client):
    client.app.state.rate_limiter = RateLimiter(limit_per_minute=2)

    assert client.get("/api/documents?language=ta").status_code == 200
    assert client.get("/api/documents?language=ta").status_code == 200
    limited = client.get("/api/documents?language=ta")

    assert limited.status_code == 429
    assert limited.json() == {"error": "rate_limited"}


def test_api_enforces_spending_cap_on_model_endpoints(client, model):
    client.app.state.spending_cap = SpendingCap(daily_cap_inr=0.25)

    first = client.post(
        "/api/documents/rental/extract",
        json={"language": "ta", "transcript": "rent 8000"},
    )
    second = client.post(
        "/api/documents/rental/extract",
        json={"language": "ta", "transcript": "rent 8000"},
    )

    assert first.status_code == 200
    assert second.status_code == 429
    assert second.json() == {"error": "spending_cap_reached"}
