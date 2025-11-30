FROM python:3.11-slim

WORKDIR /app

# Копіюємо requirements
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Копіюємо весь проект
COPY . .

# Порт
EXPOSE 8000

# Запуск
CMD ["python", "backend/main.py"]
