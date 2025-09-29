#!/bin/bash
# Автоматический запуск бота при перезагрузке системы
# Добавьте в crontab: @reboot /workspace/bot/auto_start.sh

echo "Автозапуск бота $(date)" >> /workspace/bot/autostart.log

# Ждем загрузки системы
sleep 30

# Переходим в директорию бота
cd /workspace/bot

# Устанавливаем зависимости если нужно
pip install psutil python-telegram-bot nest_asyncio requests >/dev/null 2>&1

# Запускаем бота через монитор
python bot_monitor.py start

# Запускаем систему мониторинга
nohup python bot_monitor.py monitor > monitor_daemon.log 2>&1 &

echo "Бот автозапущен $(date)" >> /workspace/bot/autostart.log