import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0") or 0)
STUDENT_ID = os.getenv("STUDENT_ID", "")  # число из адреса: /journal-app/u.<STUDENT_ID>
BASE_URL = os.getenv("BASE_URL", "https://edu.gounn.ru").rstrip("/")
TIMEZONE = os.getenv("TIMEZONE", "Europe/Moscow")
STORAGE_STATE = Path(os.getenv("STORAGE_STATE", BASE_DIR / "storage" / "state.json"))


def check() -> None:
    missing = [
        name
        for name, value in (
            ("BOT_TOKEN", BOT_TOKEN),
            ("ADMIN_ID", ADMIN_ID),
            ("STUDENT_ID", STUDENT_ID),
        )
        if not value
    ]
    if missing:
        raise SystemExit(f"Не заданы переменные окружения: {', '.join(missing)}")
