#!/bin/bash

# ПРОСТАЯ ПРОВЕРКА И АВТОВОССТАНОВЛЕНИЕ БОТА
# Запускается каждые 2 минуты

BOT_DIR="/workspace/bot"
cd "$BOT_DIR"

# Проверяем, работает ли бот
if ! pgrep -f "python.*fixed_bot.py" > /dev/null; then
    echo "[$(date)] ⚠️ БОТ НЕ РАБОТАЕТ! СРОЧНО ВОССТАНАВЛИВАЕМ!" >> auto_restart.log
    
    # Устанавливаем зависимости если нужно
    python -c "import telegram" 2>/dev/null || pip install python-telegram-bot nest_asyncio --quiet
    
    # Запускаем бота
    nohup python fixed_bot.py > bot_output.log 2>&1 &
    
    # Проверяем результат
    sleep 3
    if pgrep -f "python.*fixed_bot.py" > /dev/null; then
        echo "[$(date)] ✅ БОТ ВОССТАНОВЛЕН!" >> auto_restart.log
    else
        echo "[$(date)] ❌ ОШИБКА ВОССТАНОВЛЕНИЯ!" >> auto_restart.log
    fi
else
    echo "[$(date)] ✅ БОТ РАБОТАЕТ" >> status.log
fi