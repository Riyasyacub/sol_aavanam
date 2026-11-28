"""Application settings, read from environment variables."""
import os
from dataclasses import dataclass

# The value shipped in .env.example. Copying that file unchanged
# must not make the app believe it has a real key.
KEY_PLACEHOLDER = "your_sarvam_api_key_here"


@dataclass(frozen=True)
class Settings:
    sarvam_api_key: str

    @property
    def sarvam_key_set(self) -> bool:
        return self.sarvam_api_key not in ("", KEY_PLACEHOLDER)


def load_settings() -> Settings:
    return Settings(sarvam_api_key=os.getenv("SARVAM_API_KEY", "").strip())


settings = load_settings()
