#!/bin/bash

# 🛡️ БЕССМЕРТНЫЙ СТРАЖ БОТА 🛡️
# Этот скрипт обеспечивает абсолютную надежность работы бота 24/7

BOT_SCRIPT="bot.py"
LOG_FILE="immortal_guardian.log"
PID_FILE="bot.pid"
BOT_LOG="bot_output.log"

# Функция логирования
log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1" | tee -a $LOG_FILE
}

# Функция проверки зависимостей
check_dependencies() {
    log "🔧 Проверка и установка зависимостей..."
    
    # Устанавливаем все необходимые пакеты
    pip install python-telegram-bot httpx uvloop psutil nest-asyncio watchdog requests aiofiles schedule > /dev/null 2>&1
    
    if [ $? -eq 0 ]; then
        log "✅ Все зависимости установлены"
    else
        log "⚠️ Предупреждение при установке зависимостей, но продолжаем"
    fi
}

# Функция проверки статуса бота
is_bot_running() {
    if [ -f "$PID_FILE" ]; then
        PID=$(cat $PID_FILE)
        if ps -p $PID > /dev/null 2>&1; then
            return 0  # Бот работает
        fi
    fi
    return 1  # Бот не работает
}

# Функция запуска бота
start_bot() {
    log "🚀 Запуск бота..."
    
    # Убиваем все старые процессы
    pkill -f "python.*bot.py" > /dev/null 2>&1
    sleep 2
    
    # Проверяем зависимости перед каждым запуском
    check_dependencies
    
    # Запускаем бота
    cd "$(dirname "$0")"
    python $BOT_SCRIPT > $BOT_LOG 2>&1 &
    BOT_PID=$!
    
    echo $BOT_PID > $PID_FILE
    
    # Ждем немного и проверяем что бот запустился
    sleep 5
    
    if ps -p $BOT_PID > /dev/null 2>&1; then
        log "✅ Бот успешно запущен! PID: $BOT_PID"
        return 0
    else
        log "❌ Ошибка запуска бота!"
        return 1
    fi
}

# Функция остановки бота
stop_bot() {
    log "🛑 Остановка бота..."
    
    if [ -f "$PID_FILE" ]; then
        PID=$(cat $PID_FILE)
        if ps -p $PID > /dev/null 2>&1; then
            kill $PID
            sleep 2
            
            # Если не остановился, убиваем принудительно
            if ps -p $PID > /dev/null 2>&1; then
                kill -9 $PID
            fi
        fi
        rm -f $PID_FILE
    fi
    
    # Убиваем все процессы бота для верности
    pkill -f "python.*bot.py" > /dev/null 2>&1
    
    log "✅ Бот остановлен"
}

# Функция мониторинга
monitor_bot() {
    while true; do
        if ! is_bot_running; then
            log "⚠️ БОТ НЕ РАБОТАЕТ! НАЧИНАЕМ ВОССТАНОВЛЕНИЕ!"
            
            # Пытаемся запустить бота до 5 раз
            for attempt in {1..5}; do
                log "🔄 Попытка запуска #$attempt"
                
                if start_bot; then
                    log "🎉 ВОССТАНОВЛЕНИЕ УСПЕШНО!"
                    break
                else
                    log "❌ Попытка #$attempt неудачна"
                    sleep 10
                fi
                
                if [ $attempt -eq 5 ]; then
                    log "🆘 КРИТИЧЕСКАЯ ОШИБКА! НЕ УДАЛОСЬ ЗАПУСТИТЬ БОТА ПОСЛЕ 5 ПОПЫТОК!"
                    # Отправляем уведомление (можно добавить отправку в Telegram)
                fi
            done
        else
            log "✅ Бот работает нормально"
        fi
        
        # Проверяем каждые 30 секунд
        sleep 30
    done
}

# Основная логика
case "$1" in
    start)
        log "🛡️ ЗАПУСК БЕССМЕРТНОГО СТРАЖА"
        check_dependencies
        start_bot
        log "👀 Начинаем мониторинг..."
        monitor_bot
        ;;
    stop)
        log "🛑 Остановка стража и бота"
        stop_bot
        pkill -f "IMMORTAL_GUARDIAN.sh" > /dev/null 2>&1
        ;;
    restart)
        log "🔄 Перезапуск системы"
        stop_bot
        sleep 5
        check_dependencies
        start_bot
        ;;
    status)
        if is_bot_running; then
            PID=$(cat $PID_FILE)
            log "✅ Бот работает (PID: $PID)"
            # Показываем последние логи
            echo "📋 Последние логи:"
            tail -5 $BOT_LOG
        else
            log "❌ Бот не работает"
        fi
        ;;
    monitor)
        log "👀 Запуск мониторинга существующего бота"
        monitor_bot
        ;;
    *)
        echo "Использование: $0 {start|stop|restart|status|monitor}"
        echo ""
        echo "start   - Запустить бота с мониторингом"
        echo "stop    - Остановить бота и страж"
        echo "restart - Перезапустить всю систему"
        echo "status  - Проверить статус бота"
        echo "monitor - Только мониторинг (если бот уже запущен)"
        exit 1
        ;;
esac
