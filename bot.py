import asyncio
import logging

from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command

import config
from diary import (
    BELL_SCHEDULE,
    DiaryError,
    SessionExpired,
    format_day,
    format_week,
    get_next_school_day,
    get_week_homework,
)

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("bot")

config.check()
bot = Bot(token=config.BOT_TOKEN)
dp = Dispatcher()

SESSION_HINT = (
    "Сессия дневника истекла. Запустите на компьютере save_session.py, "
    "войдите через Госуслуги и замените storage/state.json на сервере."
)


def chunks(text: str, limit: int = 4000) -> list[str]:
    out, cur = [], ""
    for block in text.split("\n\n"):
        if cur and len(cur) + len(block) + 2 > limit:
            out.append(cur)
            cur = block
        else:
            cur = f"{cur}\n\n{block}" if cur else block
    if cur:
        out.append(cur)
    return out


def is_admin(message: types.Message) -> bool:
    return message.from_user is not None and message.from_user.id == config.ADMIN_ID


async def reply_html(msg: types.Message, text: str) -> None:
    parts = chunks(text)
    await msg.edit_text(parts[0], parse_mode="HTML")
    for p in parts[1:]:
        await msg.answer(p, parse_mode="HTML")


async def run(message: types.Message, producer) -> None:
    msg = await message.answer("⏳ Получаю данные...")
    try:
        text = await producer()
    except SessionExpired:
        await msg.edit_text(f"🔒 {SESSION_HINT}")
        return
    except DiaryError as e:
        await msg.edit_text(f"❌ {e}")
        return
    except Exception:
        log.exception("unexpected error")
        await msg.edit_text("❌ Внутренняя ошибка, подробности в логах.")
        return
    await reply_html(msg, text)


@dp.message(Command("start"))
async def start(message: types.Message):
    if not is_admin(message):
        return await message.answer("Бот только для личного использования.")
    await message.answer(
        "Привет!\n\n"
        "/dz — ДЗ на ближайший учебный день\n"
        "/dz_week — ДЗ на следующую неделю\n"
        "/dz_now — ДЗ на текущую неделю\n"
        "/zvonki — расписание звонков"
    )


@dp.message(Command("dz"))
async def dz_handler(message: types.Message):
    if not is_admin(message):
        return

    async def produce() -> str:
        day = await get_next_school_day()
        return format_day(day) if day else "Ближайших учебных дней не найдено."

    await run(message, produce)


@dp.message(Command("dz_week"))
async def dz_week_handler(message: types.Message):
    if not is_admin(message):
        return
    await run(message, lambda: _week(-1))


@dp.message(Command("dz_now"))
async def dz_now_handler(message: types.Message):
    if not is_admin(message):
        return
    await run(message, lambda: _week(0))


async def _week(week: int) -> str:
    return format_week(await get_week_homework(week))


@dp.message(Command("zvonki"))
async def zvonki_handler(message: types.Message):
    if not is_admin(message):
        return
    text = "🔔 <b>Расписание звонков:</b>\n\n" + "\n".join(BELL_SCHEDULE)
    await message.answer(text, parse_mode="HTML")


async def main():
    log.info("Бот запущен")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
