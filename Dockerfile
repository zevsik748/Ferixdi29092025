# Telegram Bot
FROM python:3.11-slim

WORKDIR /app

# Устанавливаем зависимости
COPY ../backend/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# Копируем код бота
COPY . /app/
COPY ../backend/app /app/backend/app

# Запускаем бота
CMD ["python", "bot.py"]
