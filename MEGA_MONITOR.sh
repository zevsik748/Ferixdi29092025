#!/bin/bash

# 🌟💥 МЕГА МОНИТОР - ВЕЧНЫЙ СТРАЖ БОТА 💥🌟
# РАБОТАЕТ 24/7 БЕЗ ОСТАНОВКИ!

BOT_DIR="/workspace/bot"
cd "$BOT_DIR"

LOG_FILE="mega_monitor.log"

# 📝 ЛОГИРОВАНИЕ С ЭМОДЗИ
mega_log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1" | tee -a "$LOG_FILE"
}

mega_log "🌟💥 МЕГА МОНИТОР ЗАПУЩЕН! ВЕЧНАЯ ОХРАНА ВКЛЮЧЕНА! 💥🌟"

# 🔄 БЕСКОНЕЧНЫЙ ЦИКЛ МОНИТОРИНГА
while true; do
    # Проверяем статус бота
    if pgrep -f "python.*fixed_bot.py" > /dev/null; then
        mega_log "✅ БОТ АКТИВЕН И ЗДОРОВ!"
    else
        mega_log "🚨 АВАРИЙНАЯ СИТУАЦИЯ! БОТ НЕ ОТВЕЧАЕТ!"
        mega_log "🔧 ЗАПУСКАЕМ ЭКСТРЕННОЕ ВОССТАНОВЛЕНИЕ..."
        
        # Запускаем ультра страж
        ./ULTRA_GUARDIAN.sh
        
        mega_log "⚡ ЭКСТРЕННОЕ ВОССТАНОВЛЕНИЕ ЗАВЕРШЕНО!"
    fi
    
    # Ждем 1 минуту до следующей проверки
    sleep 60
done