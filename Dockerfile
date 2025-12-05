FROM python:3.11-slim

WORKDIR /app

# Копіюємо requirements
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Копіюємо весь проект
COPY . .

# Порт
EXPOSE 8000

# Environment для уникнення конфліктів
ENV PYTHONUNBUFFERED=1
ENV TELEGRAM_BOT_SINGLE_INSTANCE=1

# Запуск з graceful shutdown
CMD ["python", "backend/main.py"]
