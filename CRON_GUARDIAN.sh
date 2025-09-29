#!/bin/bash

# 🆘🔥 СИСТЕМНЫЙ CRON GUARDIAN 🔥🆘
# ФИНАЛЬНАЯ СТРАХОВКА НА СЛУЧАЙ ВСЕХ ПАДЕНИЙ

BOT_DIR="/workspace/bot"
cd "$BOT_DIR"

CRON_LOG="cron_guardian.log"

# 📝 CRON ЛОГИРОВАНИЕ
cron_log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] 🆘 $1" >> "$CRON_LOG"
}

cron_log "CRON GUARDIAN ЗАПУЩЕН!"

# Проверяем основную систему
ULTIMATE_RUNNING=$(pgrep -f "ULTIMATE_SYSTEM.sh" | wc -l)
BOT_RUNNING=$(pgrep -f "python.*fixed_bot.py" | wc -l)

cron_log "Основная система: $ULTIMATE_RUNNING процессов"
cron_log "Бот: $BOT_RUNNING процессов"

# Если что-то не работает - запускаем всё заново
if [ "$ULTIMATE_RUNNING" -eq 0 ] || [ "$BOT_RUNNING" -eq 0 ]; then
    cron_log "🚨 СИСТЕМЫ НЕ РАБОТАЮТ! EMERGENCY RESTART!"
    
    # Убиваем всё
    pkill -f "ULTIMATE_SYSTEM.sh" 2>/dev/null || true
    pkill -f "fixed_bot.py" 2>/dev/null || true
    sleep 3
    
    # Запускаем заново
    nohup bash ULTIMATE_SYSTEM.sh > ultimate_daemon.log 2>&1 &
    
    cron_log "🔥 EMERGENCY RESTART ЗАВЕРШЕН!"
else
    cron_log "✅ ВСЕ СИСТЕМЫ РАБОТАЮТ!"
fi