#!/bin/bash

# ЭКСТРЕННЫЙ ЗАПУСК БОТА - ИСПОЛЬЗУЕТСЯ В КРИТИЧЕСКИХ СИТУАЦИЯХ
echo "🚨 ЭКСТРЕННЫЙ ЗАПУСК БОТА!"

BOT_DIR="/workspace/bot"
cd "$BOT_DIR"

# Останавливаем все старые процессы
echo "🛑 Останавливаем старые процессы..."
pkill -f "python.*fixed_bot.py" 2>/dev/null || true
pkill -f "bot_monitor" 2>/dev/null || true
sleep 3

# Устанавливаем зависимости принудительно
echo "📦 ПРИНУДИТЕЛЬНАЯ УСТАНОВКА ЗАВИСИМОСТЕЙ..."
pip install --force-reinstall python-telegram-bot==22.4 nest_asyncio==1.6.0

# Проверяем установку
python -c "import telegram; import nest_asyncio; print('✅ Зависимости OK')" || {
    echo "❌ КРИТИЧЕСКАЯ ОШИБКА: Не могу установить зависимости!"
    exit 1
}

# Запускаем бота с полным логированием
echo "🚀 ЭКСТРЕННЫЙ ЗАПУСК БОТА..."
python fixed_bot.py &
BOT_PID=$!

# Ждем и проверяем
sleep 5
if ps -p $BOT_PID > /dev/null; then
    echo "✅ БОТ ЭКСТРЕННО ЗАПУЩЕН! PID: $BOT_PID"
    
    # Запускаем мониторинг в фоне
    nohup bash bot_monitor.sh > monitor.log 2>&1 &
    echo "🔍 МОНИТОРИНГ АКТИВИРОВАН!"
    
    echo "💪 БОТ ТЕПЕРЬ РАБОТАЕТ ПОСТОЯННО!"
else
    echo "❌ ЭКСТРЕННЫЙ ЗАПУСК НЕУДАЧЕН!"
    echo "📋 Лог ошибок:"
    tail -20 bot_output.log 2>/dev/null || echo "Лог недоступен"
    exit 1
fi