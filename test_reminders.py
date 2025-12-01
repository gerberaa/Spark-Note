#!/usr/bin/env python3
"""
Тестовый скрипт для проверки работы напоминаний
"""
import asyncio
import json
import os
import sys
from datetime import datetime, timezone

# Добавляем путь к backend директории
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))

from reminder_service import ReminderService
from storage import NotesStorage

# Настройки
BOT_TOKEN = "8190656593:AAGDoWrEyrO5U9Jfew0bp_Im0VgfrfyiMZw"
CHANNEL_ID = os.getenv("CHANNEL_ID")
DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
NOTES_FILE = os.path.join(DATA_DIR, "notes.json")

async def test_reminders():
    """Тестирование системы напоминаний"""
    from telegram.ext import Application

    print("🔧 Тестирование системы напоминаний...")

    # Инициализация сервисов
    storage = NotesStorage(NOTES_FILE)
    bot_app = Application.builder().token(BOT_TOKEN).build()
    reminder_service = ReminderService(bot_app.bot, storage, CHANNEL_ID)

    print("\n📋 Проверка текущих данных:")
    data = storage._load_raw()

    for user_id, notes in data.items():
        for note in notes:
            if note.get('reminder_time'):
                reminder_time = note.get('reminder_time')
                reminder_sent = note.get('reminder_sent', False)
                print(f"User {user_id}: Note {note['id']}")
                print(f"  Reminder: {reminder_time}")
                print(f"  Sent: {reminder_sent}")

                # Проверяем время
                if reminder_time.endswith('Z'):
                    reminder_dt = datetime.fromisoformat(reminder_time.replace('Z', '+00:00'))
                else:
                    reminder_dt = datetime.fromisoformat(reminder_time)

                if reminder_dt.tzinfo is None:
                    reminder_dt = reminder_dt.replace(tzinfo=timezone.utc)

                now = datetime.now(timezone.utc)
                print(f"  Now: {now}")
                print(f"  Should send: {now >= reminder_dt}")
                print()

    print("🔄 Запуск проверки напоминаний...")
    await reminder_service.check_reminders()

    print("✅ Проверка завершена!")

    # Проверяем результаты
    data = storage._load_raw()
    pending_count = 0

    for user_id, notes in data.items():
        for note in notes:
            if note.get('reminder_time') and not note.get('reminder_sent', False):
                pending_count += 1

    print(f"\n📊 Осталось неотправленных напоминаний: {pending_count}")

if __name__ == "__main__":
    asyncio.run(test_reminders())