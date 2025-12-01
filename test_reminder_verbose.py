import asyncio
import json
import os
import sys
import logging
from datetime import datetime, timezone

# Добавляем путь к backend директории
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))

from storage import NotesStorage
from reminder_service import ReminderService
from telegram.ext import Application

# Настройка логирования
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')

async def test_reminder_service():
    """Тестирование только сервиса напоминаний с подробным логированием"""
    print("Starting verbose reminder service test...")

    # Настройки
    BOT_TOKEN = "8190656593:AAGDoWrEyrO5U9Jfew0bp_Im0VgfrfyiMZw"
    DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
    NOTES_FILE = os.path.join(DATA_DIR, "notes.json")

    # Инициализация
    storage = NotesStorage(NOTES_FILE)
    bot_app = Application.builder().token(BOT_TOKEN).build()
    reminder_service = ReminderService(bot_app.bot, storage, None)

    print("Checking for pending reminders...")

    # Сначала проверим данные вручную
    data = storage._load_raw()
    now = datetime.now(timezone.utc)

    for user_id, notes in data.items():
        for note in notes:
            if note.get('reminder_time') and not note.get('reminder_sent', False):
                reminder_time = note.get('reminder_time')
                print(f"Found pending reminder: User {user_id}, Note {note['id']}, Time: {reminder_time}")

                # Парсим время
                if reminder_time.endswith('Z'):
                    reminder_dt = datetime.fromisoformat(reminder_time.replace('Z', '+00:00'))
                else:
                    reminder_dt = datetime.fromisoformat(reminder_time)

                if reminder_dt.tzinfo is None:
                    reminder_dt = reminder_dt.replace(tzinfo=timezone.utc)

                print(f"  Parsed time: {reminder_dt}")
                print(f"  Current time: {now}")
                print(f"  Should send: {now >= reminder_dt}")

    # Запускаем одну проверку
    print("\nRunning reminder check...")
    await reminder_service.check_reminders()

    print("Reminder check completed!")

    # Проверяем результаты
    data = storage._load_raw()
    pending_count = 0

    for user_id, notes in data.items():
        for note in notes:
            if note.get('reminder_time') and not note.get('reminder_sent', False):
                pending_count += 1

    print(f"\nRemaining pending reminders: {pending_count}")

if __name__ == "__main__":
    asyncio.run(test_reminder_service())