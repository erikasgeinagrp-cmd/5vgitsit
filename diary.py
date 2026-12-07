"""Работа с электронным дневником edu.gounn.ru без браузера.

Сессия (куки) берётся из storage/state.json, который создаёт save_session.py.
Файл читается при каждом запросе, поэтому его можно заменить без перезапуска бота.
"""
import html
import json
import re
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import httpx
from bs4 import BeautifulSoup

from config import BASE_URL, STORAGE_STATE, STUDENT_ID, TIMEZONE

BELL_SCHEDULE = [
    "1 урок — 8:00–8:40",
    "2 урок — 8:55–9:35",
    "3 урок — 9:50–10:30",
    "4 урок — 10:45–11:25",
    "5 урок — 11:40–12:20",
    "6 урок — 12:35–13:15",
    "7 урок — 13:25–14:05",
    "8 урок — 14:20–15:00",
    "9 урок — 15:15–15:55",
    "10 урок — 16:05–16:45",
    "11 урок — 16:55–17:35",
    "12 урок — 17:45–18:25",
]

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/130.0 Safari/537.36"
    ),
    "Accept-Language": "ru-RU,ru;q=0.9",
}


class DiaryError(Exception):
    """Не удалось получить данные дневника."""


class SessionExpired(DiaryError):
    """Сессия отсутствует или истекла — нужно заново запустить save_session.py."""


@dataclass
class Lesson:
    number: str
    time: str
    subject: str
    homework: str = ""

    @property
    def has_task(self) -> bool:
        hw = self.homework.strip(" .").lower()
        return bool(hw) and hw != "без задания"


@dataclass
class Day:
    title: str
    date: date | None
    lessons: list[Lesson] = field(default_factory=list)


def _text(node) -> str:
    return re.sub(r"\s+", " ", node.get_text(" ", strip=True)) if node else ""


def _guess_date(title: str, today: date) -> date | None:
    m = re.search(r"(\d{1,2})\.(\d{2})", title)
    if not m:
        return None
    day, month = int(m.group(1)), int(m.group(2))
    try:
        d = date(today.year, month, day)
    except ValueError:
        return None
    # переход через Новый год
    if d - today > timedelta(days=180):
        d = d.replace(year=d.year - 1)
    elif today - d > timedelta(days=180):
        d = d.replace(year=d.year + 1)
    return d


def parse_week(page_html: str, today: date) -> list[Day]:
    soup = BeautifulSoup(page_html, "html.parser")
    days: list[Day] = []
    for d in soup.select(".dnevnik-day"):
        title = _text(d.select_one(".dnevnik-day__title"))
        day = Day(title=title, date=_guess_date(title, today))
        for l in d.select(".dnevnik-lesson"):
            subject = _text(l.select_one(".js-rt_licey-dnevnik-subject"))
            day.lessons.append(
                Lesson(
                    number=_text(l.select_one(".dnevnik-lesson__number")).rstrip("."),
                    time=_text(l.select_one(".dnevnik-lesson__time")),
                    subject=subject,
                    homework=_text(l.select_one(".dnevnik-lesson__task")),
                )
            )
        days.append(day)
    return days


def _load_cookies() -> httpx.Cookies:
    if not STORAGE_STATE.exists():
        raise SessionExpired("Файл сессии не найден (storage/state.json)")
    data = json.loads(STORAGE_STATE.read_text(encoding="utf-8"))
    jar = httpx.Cookies()
    for c in data.get("cookies", []):
        domain = c.get("domain", "")
        # нужны только куки дневника, куки Госуслуг в запросах не участвуют
        if domain.lstrip(".").endswith("gounn.ru"):
            jar.set(c["name"], c["value"], domain=domain, path=c.get("path", "/"))
    return jar


def now_local() -> datetime:
    return datetime.now(ZoneInfo(TIMEZONE))


async def fetch_week(week: int) -> list[Day]:
    """week=0 — текущая неделя, -1 — следующая, 1 — прошлая (как в ссылках дневника)."""
    url = f"{BASE_URL}/journal-app/u.{STUDENT_ID}/week.{week}"
    expected_host = httpx.URL(BASE_URL).host
    async with httpx.AsyncClient(
        cookies=_load_cookies(),
        headers=HEADERS,
        follow_redirects=True,
        timeout=30,
    ) as client:
        try:
            r = await client.get(url)
        except httpx.HTTPError as e:
            raise DiaryError(f"Дневник недоступен: {e.__class__.__name__}") from e

    if r.url.host != expected_host or r.status_code in (401, 403):
        raise SessionExpired("Сессия истекла (дневник перенаправил на вход)")
    if r.status_code != 200:
        raise DiaryError(f"Дневник вернул HTTP {r.status_code}")
    if "journal-user-logout-action" not in r.text and "dnevnik-day" not in r.text:
        raise SessionExpired("Сессия истекла (страница без авторизации)")

    return parse_week(r.text, now_local().date())


async def get_next_school_day() -> Day | None:
    today = now_local().date()
    days: list[Day] = []
    for week in (0, -1):
        try:
            days += await fetch_week(week)
        except SessionExpired:
            raise
        except DiaryError:
            if week == 0:
                raise
    for d in sorted((d for d in days if d.date), key=lambda d: d.date):
        if d.date > today and d.lessons:
            return d
    return None


async def get_week_homework(week: int = -1) -> list[Day]:
    return await fetch_week(week)


def format_day(day: Day) -> str:
    lines = [f"📅 <b>{html.escape(day.title)}</b>"]
    tasks = [l for l in day.lessons if l.has_task]
    for l in tasks:
        lines.append(
            f"{html.escape(l.number)}. <b>{html.escape(l.subject)}</b> — "
            f"{html.escape(l.homework)}"
        )
    if not tasks:
        lines.append("Домашних заданий нет 🎉")
    return "\n".join(lines)


def format_week(days: list[Day]) -> str:
    parts = [format_day(d) for d in days if d.lessons]
    return "\n\n".join(parts) if parts else "На этой неделе уроков нет."
