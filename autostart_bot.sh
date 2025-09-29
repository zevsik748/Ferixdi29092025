#!/bin/bash

# Скрипт автозагрузки бота при старте системы
cd /workspace/bot

# Ждем немного для стабилизации системы
sleep 10

# Убиваем старые процессы
pkill -f "python.*bot.py" > /dev/null 2>&1
pkill -f "IMMORTAL_GUARDIAN" > /dev/null 2>&1
sleep 5

# Запускаем БЕССМЕРТНОГО СТРАЖА
nohup bash IMMORTAL_GUARDIAN.sh start > autostart.log 2>&1 &

echo "[$(date '+%Y-%m-%d %H:%M:%S')] 🔥 АВТОЗАГРУЗКА БОТА ВЫПОЛНЕНА!" >> autostart.log
