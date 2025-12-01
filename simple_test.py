import asyncio
import json
import os
import sys
from datetime import datetime, timezone

# Добавляем путь к backend директории
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))

from storage import NotesStorage

def test_reminder_logic():
    """Тестирование логики напоминаний"""
    print("Testing reminder logic...")

    # Проверяем данные
    data_path = os.path.join('data', 'notes.json')
    with open(data_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    now = datetime.now(timezone.utc)

    for user_id, notes in data.items():
        for note in notes:
            if note.get('reminder_time') and not note.get('reminder_sent', False):
                reminder_time = note.get('reminder_time')
                print(f"User {user_id}: Note {note['id']}")
                print(f"  Reminder time: {reminder_time}")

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
                print()

if __name__ == "__main__":
    test_reminder_logic()