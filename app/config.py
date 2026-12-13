"""Application settings, read from environment variables."""
import os
from dataclasses import dataclass
from pathlib import Path

# The value shipped in .env.example. Copying that file unchanged
# must not make the app believe it has a real key.
KEY_PLACEHOLDER = "your_sarvam_api_key_here"


@dataclass(frozen=True)
class Settings:
    sarvam_api_key: str
    access_code: str = ""
    rate_limit_per_minute: int = 30
    daily_spend_cap_inr: float = 0.0
    db_path: str = ""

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


def _default_db_path() -> str:
    srv_data = Path("/srv/data")
    if srv_data.is_dir():
        return str(srv_data / "sol_aavanam.db")
    return str(Path(__file__).resolve().parent.parent / "data" / "sol_aavanam.db")


def load_settings() -> Settings:
    return Settings(
        sarvam_api_key=os.getenv("SARVAM_API_KEY", "").strip(),
        access_code=os.getenv("APP_ACCESS_CODE", "").strip(),
        rate_limit_per_minute=_int_env("RATE_LIMIT_PER_MINUTE", 30),
        daily_spend_cap_inr=_float_env("DAILY_SPEND_CAP_INR", 0.0),
        db_path=os.getenv("DB_PATH", "").strip() or _default_db_path(),
    )


settings = load_settings()
