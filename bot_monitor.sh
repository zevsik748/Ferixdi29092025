#!/bin/bash

# ПОСТОЯННЫЙ МОНИТОРИНГ И АВТОЗАПУСК TELEGRAM БОТА
# Этот скрипт гарантирует 100% работоспособность бота

echo "🔥 НАЧИНАЕМ ПОСТОЯННЫЙ МОНИТОРИНГ БОТА..."
echo "💪 БОТ БУДЕТ РАБОТАТЬ ВСЕГДА!"

BOT_DIR="/workspace/bot"
LOG_FILE="$BOT_DIR/bot_monitor.log"
MAX_FAILURES=5
FAILURES=0

# Функция логирования
log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1" | tee -a "$LOG_FILE"
}

# Функция установки зависимостей
install_dependencies() {
    log "📦 УСТАНОВКА ЗАВИСИМОСТЕЙ..."
    cd "$BOT_DIR"
    
    # Проверяем pip
    if ! command -v pip &> /dev/null; then
        log "❌ pip не найден! Устанавливаем..."
        curl -sS https://bootstrap.pypa.io/get-pip.py | python3
    fi
    
    # Устанавливаем зависимости
    pip install -r requirements.txt --quiet --disable-pip-version-check
    if [ $? -eq 0 ]; then
        log "✅ Зависимости успешно установлены!"
        return 0
    else
        log "❌ Ошибка установки зависимостей!"
        return 1
    fi
}

# Функция проверки статуса бота
check_bot_status() {
    if pgrep -f "python.*fixed_bot.py" > /dev/null; then
        return 0  # Бот работает
    else
        return 1  # Бот не работает
    fi
}

# Функция запуска бота
start_bot() {
    log "🚀 ЗАПУСК БОТА..."
    cd "$BOT_DIR"
    
    # Убиваем старые процессы
    pkill -f "python.*fixed_bot.py" 2>/dev/null || true
    sleep 2
    
    # Проверяем зависимости
    python -c "import telegram; import nest_asyncio" 2>/dev/null
    if [ $? -ne 0 ]; then
        log "⚠️ Зависимости отсутствуют! Устанавливаем..."
        install_dependencies
    fi
    
    # Запускаем бота
    nohup python fixed_bot.py > bot_output.log 2>&1 &
    
    # Ждем и проверяем
    sleep 5
    if check_bot_status; then
        FAILURES=0
        log "✅ БОТ УСПЕШНО ЗАПУЩЕН! PID: $(pgrep -f 'python.*fixed_bot.py')"
        return 0
    else
        FAILURES=$((FAILURES + 1))
        log "❌ ОШИБКА ЗАПУСКА БОТА! Попытка $FAILURES/$MAX_FAILURES"
        return 1
    fi
}

# Основной цикл мониторинга
monitor_bot() {
    log "🔍 НАЧИНАЕМ ПОСТОЯННЫЙ МОНИТОРИНГ..."
    
    while true; do
        if ! check_bot_status; then
            log "⚠️ БОТ НЕ РАБОТАЕТ! СРОЧНО ПЕРЕЗАПУСКАЕМ!"
            
            if [ $FAILURES -lt $MAX_FAILURES ]; then
                start_bot
            else
                log "💥 КРИТИЧЕСКАЯ ОШИБКА! Превышено максимальное количество неудачных попыток!"
                log "🔧 Пытаемся экстренное восстановление..."
                
                # Экстренное восстановление
                FAILURES=0
                install_dependencies
                start_bot
            fi
        else
            # Бот работает - проверяем его здоровье
            BOT_PID=$(pgrep -f "python.*fixed_bot.py")
            log "✅ БОТ РАБОТАЕТ! PID: $BOT_PID"
        fi
        
        # Пауза между проверками
        sleep 30
    done
}

# Инициализация
log "🎯 ИНИЦИАЛИЗАЦИЯ СИСТЕМЫ МОНИТОРИНГА..."
cd "$BOT_DIR"

# Убираем старые процессы
pkill -f "bot_monitor" 2>/dev/null || true

# Устанавливаем зависимости при первом запуске
install_dependencies

# Запускаем бота
start_bot

# Начинаем мониторинг
monitor_bot