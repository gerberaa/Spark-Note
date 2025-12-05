#!/bin/bash

# Скрипт для безпечного зупинення всіх екземплярів бота перед запуском нового

echo "🔄 Stopping any existing bot instances..."

# Зупиняємо всі Python процеси що можуть бути ботом
pkill -f "python.*main.py" 2>/dev/null || true
pkill -f "python.*bot" 2>/dev/null || true

# Чекаємо щоб процеси зупинились
sleep 5

echo "✅ Ready to start new instance"

# Запускаємо новий екземпляр
exec python backend/main.py