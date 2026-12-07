# tg_dnevnik_bot

Telegram-бот: домашние задания из электронного дневника edu.gounn.ru.
Без браузера — обычные HTTP-запросы с куками, поэтому хватает ~100 МБ памяти.

## Команды
- `/dz` — ДЗ на ближайший учебный день
- `/dz_week` — ДЗ на следующую неделю, `/dz_now` — на текущую
- `/zvonki` — расписание звонков

## Запуск
1. На своём компьютере: `pip install -r requirements-session.txt && playwright install chromium && python save_session.py`
   (вход через Госуслуги вручную) → появится `storage/state.json`.
2. `cp .env.example .env` и заполните `BOT_TOKEN`, `ADMIN_ID`, `STUDENT_ID`.
3. `pip install -r requirements.txt && python bot.py`

### Docker
```
docker build -t dnevnik-bot .
docker run -d --restart=always --env-file .env \
  -v $(pwd)/storage:/app/storage dnevnik-bot
```

## Когда сессия истекла
Бот напишет «Сессия дневника истекла». Повторите шаг 1 и замените `storage/state.json`
на сервере — перезапускать бота не нужно, файл читается при каждом запросе.

## Секреты
`.env` и `storage/state.json` — это доступ к боту и к дневнику. Не публикуйте их
в Git (они уже в `.gitignore`) и не отправляйте другим.

## Вариант для класса: сайт вместо бота (рекомендуется)
Статическая страница `docs/index.html` на GitHub Pages: без сервера, открывается в любом
браузере, обновляется раз в час через GitHub Actions. Оценки и имя ученика на сайт не попадают.

1. Создайте **публичный** репозиторий на GitHub и загрузите туда проект (без `.env` и `storage/state.json`).
2. Settings → Pages → Source: **GitHub Actions**.
3. Settings → Secrets and variables → Actions → New repository secret:
   - `STATE_JSON` — полное содержимое `storage/state.json` (после `save_session.py`),
   - `STUDENT_ID` — число из адреса дневника (`/journal-app/u.<число>`).
4. Вкладка Actions → update-site → Run workflow. Ссылка на сайт появится в логе деплоя; её и раздайте классу.

Если сессия истекла, сборка падает (GitHub пришлёт письмо), а на сайте остаётся прошлая версия
с пометкой «Обновлено» и предупреждением через 6 часов. Тогда снова `save_session.py` и обновите секрет `STATE_JSON`.
Если дневник не пускает с серверов GitHub — запускайте `python build_site.py` дома по расписанию
и выкладывайте `docs/` на любой статический хостинг.
Бот (`bot.py`) остаётся как необязательный вариант.
