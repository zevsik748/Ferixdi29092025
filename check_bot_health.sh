#!/bin/bash

# Скрипт проверки здоровья бота
HEALTH_LOG="health_check.log"
BOT_PID_FILE="bot.pid"
GUARDIAN_SCRIPT="IMMORTAL_GUARDIAN.sh"

log_health() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1" >> $HEALTH_LOG
}

# Проверяем запущен ли основной бот
if [ -f "$BOT_PID_FILE" ]; then
    BOT_PID=$(cat $BOT_PID_FILE)
    if ps -p $BOT_PID > /dev/null 2>&1; then
        log_health "✅ Бот работает (PID: $BOT_PID)"
    else
        log_health "❌ Бот не работает! Запускаем экстренное восстановление!"
        
        # Запускаем экстренное восстановление
        pkill -f "IMMORTAL_GUARDIAN" > /dev/null 2>&1
        sleep 2
        nohup bash $GUARDIAN_SCRIPT start > emergency_restart.log 2>&1 &
        
        log_health "🚨 ЭКСТРЕННОЕ ВОССТАНОВЛЕНИЕ АКТИВИРОВАНО!"
    fi
else
    log_health "❌ PID файл не найден! Запускаем полное восстановление!"
    
    # Полное восстановление
    pkill -f "python.*bot.py" > /dev/null 2>&1
    pkill -f "IMMORTAL_GUARDIAN" > /dev/null 2>&1
    sleep 3
    nohup bash $GUARDIAN_SCRIPT start > full_recovery.log 2>&1 &
    
    log_health "🔥 ПОЛНОЕ ВОССТАНОВЛЕНИЕ АКТИВИРОВАНО!"
fi

# Проверяем работает ли страж
if ! pgrep -f "IMMORTAL_GUARDIAN" > /dev/null; then
    log_health "⚠️ Страж не работает! Перезапускаем..."
    nohup bash $GUARDIAN_SCRIPT start > guardian_restart.log 2>&1 &
    log_health "🛡️ СТРАЖ ПЕРЕЗАПУЩЕН!"
fi
