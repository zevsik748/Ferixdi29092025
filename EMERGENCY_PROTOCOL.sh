#!/bin/bash

# 🆘🔥 EMERGENCY PROTOCOL - ФИНАЛЬНАЯ ЗАЩИТА! 🔥🆘
# ЗАПУСКАЕТСЯ ЧЕРЕЗ CRON КАЖДЫЕ 10 МИНУТ!

BOT_DIR="/workspace/bot"
cd "$BOT_DIR"

EMERGENCY_LOG="emergency_protocol.log"

# 📝 ЭКСТРЕННОЕ ЛОГИРОВАНИЕ
emergency_log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] 🆘 $1" | tee -a "$EMERGENCY_LOG"
}

emergency_log "EMERGENCY PROTOCOL АКТИВИРОВАН!"

# 🔍 ПРОВЕРЯЕМ ВСЕ КОМПОНЕНТЫ
BOT_RUNNING=$(pgrep -f "python.*fixed_bot.py" | wc -l)
MONITOR_RUNNING=$(pgrep -f "MEGA_MONITOR.sh" | wc -l)

emergency_log "Статус бота: $BOT_RUNNING процессов"
emergency_log "Статус монитора: $MONITOR_RUNNING процессов"

# 🚨 ЕСЛИ ЧТО-ТО НЕ ТАК - ПОЛНЫЙ ПЕРЕЗАПУСК!
if [ "$BOT_RUNNING" -eq 0 ] || [ "$MONITOR_RUNNING" -eq 0 ]; then
    emergency_log "🚨 КРИТИЧЕСКАЯ СИТУАЦИЯ! ЗАПУСКАЕМ ПОЛНЫЙ RESTART!"
    
    # Убиваем все
    pkill -f "MEGA_MONITOR.sh" 2>/dev/null || true
    pkill -f "fixed_bot.py" 2>/dev/null || true
    sleep 3
    
    # Запускаем СУПЕР ЛОНЧЕР
    chmod +x SUPER_LAUNCHER.sh
    ./SUPER_LAUNCHER.sh
    
    emergency_log "🔥 ПОЛНЫЙ RESTART ЗАВЕРШЕН!"
else
    emergency_log "✅ ВСЕ СИСТЕМЫ В НОРМЕ!"
fi