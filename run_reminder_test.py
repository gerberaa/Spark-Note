import asyncio
import os
import sys
import logging

# Добавляем путь к backend директории
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))

from storage import NotesStorage
from reminder_service import ReminderService
from telegram.ext import Application

# Настройка логирования
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')

async def run_reminder_test():
    """Запуск сервиса напоминаний на 5 минут"""
    print("Starting reminder service for 5 minutes...")

    # Настройки
    BOT_TOKEN = "8190656593:AAGDoWrEyrO5U9Jfew0bp_Im0VgfrfyiMZw"
    DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
    NOTES_FILE = os.path.join(DATA_DIR, "notes.json")

    # Инициализация
    storage = NotesStorage(NOTES_FILE)
    bot_app = Application.builder().token(BOT_TOKEN).build()
    reminder_service = ReminderService(bot_app.bot, storage, None)

    print("Reminder service started. Will run for 5 minutes...")

    # Запускаем сервис на 5 минут
    try:
        # Запускаем проверку каждые 30 секунд
        for i in range(10):  # 10 проверок по 30 секунд = 5 минут
            print(f"Check {i+1}/10...")
            await reminder_service.check_reminders()
            await asyncio.sleep(30)
    except KeyboardInterrupt:
        print("Stopped by user")

    print("Reminder service test completed!")

if __name__ == "__main__":
    asyncio.run(run_reminder_test())