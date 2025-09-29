"""Configuration helpers for the Possibl One Meet backend."""

from __future__ import annotations

import os
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.environ.get("POSSIBL_DATA_DIR", BASE_DIR))

CLIENT_SECRET_FILE = Path(
    os.environ.get("POSSIBL_CLIENT_SECRET", DATA_DIR / "client_secret.json")
)
TOKEN_FILE = Path(os.environ.get("POSSIBL_TOKEN_FILE", DATA_DIR / "token.json"))

SCOPES = (
    "https://www.googleapis.com/auth/calendar",
)


class Settings:
    """Runtime settings access."""

    client_secret_file: Path = CLIENT_SECRET_FILE
    token_file: Path = TOKEN_FILE
    scopes: tuple[str, ...] = SCOPES
    calendar_id: str | None = os.environ.get("POSSIBL_CALENDAR_ID")


settings = Settings()

