"""Собирает статическую страницу docs/index.html с домашними заданиями.

Запуск: python build_site.py   (нужны STUDENT_ID и storage/state.json)
Код выхода 2 — сессия истекла (старая страница на сайте остаётся как есть).
"""
import asyncio
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import diary

ROOT = Path(__file__).resolve().parent
TEMPLATE = ROOT / "site_template.html"
OUT_DIR = ROOT / "docs"
WEEKS = ((0, "Эта неделя"), (-1, "Следующая неделя"))


def week_to_json(days: list[diary.Day]) -> list[dict]:
    return [
        {
            "title": d.title,
            "date": d.date.isoformat() if d.date else None,
            "lessons_total": len(d.lessons),
            "tasks": [
                {"n": l.number, "subject": l.subject, "text": l.homework}
                for l in d.lessons
                if l.has_task
            ],
        }
        for d in days
    ]


def render(weeks: list[dict]) -> str:
    payload = {"generated": datetime.now(timezone.utc).isoformat(), "weeks": weeks}
    data = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    return TEMPLATE.read_text(encoding="utf-8").replace("__DATA__", data)


async def main() -> int:
    weeks = []
    for offset, label in WEEKS:
        try:
            days = await diary.fetch_week(offset)
        except diary.SessionExpired as e:
            print(f"SESSION EXPIRED: {e}", file=sys.stderr)
            return 2
        except diary.DiaryError as e:
            print(f"ERROR: {e}", file=sys.stderr)
            return 1
        weeks.append({"label": label, "days": week_to_json(days)})

    OUT_DIR.mkdir(exist_ok=True)
    (OUT_DIR / "index.html").write_text(render(weeks), encoding="utf-8")
    print("docs/index.html обновлён")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
