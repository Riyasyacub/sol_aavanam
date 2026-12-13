"""Application settings, read from environment variables."""
import os
from dataclasses import dataclass

# The value shipped in .env.example. Copying that file unchanged
# must not make the app believe it has a real key.
KEY_PLACEHOLDER = "your_sarvam_api_key_here"


@dataclass(frozen=True)
class Settings:
    sarvam_api_key: str
    access_code: str = ""
    rate_limit_per_minute: int = 30
    daily_spend_cap_inr: float = 0.0

    @property
    def sarvam_key_set(self) -> bool:
        return self.sarvam_api_key not in ("", KEY_PLACEHOLDER)


def _int_env(name: str, default: int) -> int:
    raw = os.getenv(name, "").strip()
    try:
        return int(raw) if raw else default
    except ValueError:
        return default


def _float_env(name: str, default: float) -> float:
    raw = os.getenv(name, "").strip()
    try:
        return float(raw) if raw else default
    except ValueError:
        return default


def load_settings() -> Settings:
    return Settings(
        sarvam_api_key=os.getenv("SARVAM_API_KEY", "").strip(),
        access_code=os.getenv("APP_ACCESS_CODE", "").strip(),
        rate_limit_per_minute=_int_env("RATE_LIMIT_PER_MINUTE", 30),
        daily_spend_cap_inr=_float_env("DAILY_SPEND_CAP_INR", 0.0),
    )


settings = load_settings()
