import json
import os
from datetime import datetime, timedelta, timezone

# Создаем тестовое напоминание на ближайшее время
data_path = os.path.join('data', 'notes.json')

# Загружаем текущие данные
with open(data_path, 'r', encoding='utf-8') as f:
    data = json.load(f)

# Создаем новое напоминание через 2 минуты
now = datetime.now(timezone.utc)
reminder_time = (now + timedelta(minutes=2)).isoformat()

test_note = {
    'id': int(now.timestamp() * 1000),
    'user_id': '7595525097',
    'title': 'Тестове нагадування',
    'content': 'Це тестове нагадування для перевірки нового HTML форматування. Повинно відображатися правильно з жирним шрифтом.',
    'color': 'blue',
    'date': now.isoformat(),
    'reminder_time': reminder_time,
    'reminder_sent': False
}

# Добавляем заметку пользователю
if '7595525097' not in data:
    data['7595525097'] = []

data['7595525097'].append(test_note)

# Сохраняем
with open(data_path, 'w', encoding='utf-8') as f:
    json.dump(data, f, ensure_ascii=False, indent=2)

print(f"Створено тестове нагадування:")
print(f"ID: {test_note['id']}")
print(f"Час: {reminder_time}")
print(f"Повідомлення буде відправлено через 2 хвилини")