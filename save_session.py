"""Запускается ТОЛЬКО на вашем компьютере (нужен Playwright и окно браузера).
Сохраняет сессию в storage/state.json, затем файл копируется на сервер."""
import os

from playwright.sync_api import sync_playwright

os.makedirs("storage", exist_ok=True)

with sync_playwright() as p:
    browser = p.chromium.launch(headless=False)
    context = browser.new_context()
    page = context.new_page()
    page.goto("https://edu.gounn.ru/elk")

    print("=" * 50)
    print("1. Войди через Госуслуги")
    print("2. Выбери ученика")
    print("3. Дождись полной загрузки дневника")
    print("4. Вернись в это окно и нажми Enter")
    print("=" * 50)
    input("\nНажми Enter, когда зайдёшь в дневник...")

    context.storage_state(path="storage/state.json")
    print("\n✅ Сессия сохранена в storage/state.json")
    browser.close()
