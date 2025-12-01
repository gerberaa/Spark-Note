import asyncio
import json
import os
import sys
from datetime import datetime, timezone

# Добавляем путь к backend директории
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))

from storage import NotesStorage
from reminder_service import ReminderService
from telegram.ext import Application

async def test_reminder_service():
    """Тестирование только сервиса напоминаний"""
    print("Starting reminder service test...")

    # Настройки
    BOT_TOKEN = "8190656593:AAGDoWrEyrO5U9Jfew0bp_Im0VgfrfyiMZw"
    DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
    NOTES_FILE = os.path.join(DATA_DIR, "notes.json")

    # Инициализация
    storage = NotesStorage(NOTES_FILE)
    bot_app = Application.builder().token(BOT_TOKEN).build()
    reminder_service = ReminderService(bot_app.bot, storage, None)

    print("Checking for pending reminders...")

    # Запускаем одну проверку
    await reminder_service.check_reminders()

    print("Reminder check completed!")

if __name__ == "__main__":
    asyncio.run(test_reminder_service())