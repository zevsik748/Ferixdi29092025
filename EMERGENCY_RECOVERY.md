# 🚨 ЭКСТРЕННОЕ ВОССТАНОВЛЕНИЕ БОТА

## В случае сбоя бота выполните:

### 1. НЕМЕДЛЕННАЯ ПРОВЕРКА
```bash
cd /workspace/bot
ps aux | grep -E "(fixed_bot|bot_monitor)" | grep -v grep
```

### 2. ЕСЛИ ПРОЦЕССОВ НЕТ - БЫСТРЫЙ ЗАПУСК
```bash
# Установка зависимостей
pip install psutil python-telegram-bot nest_asyncio requests

# Запуск бота
python bot_monitor.py start

# Запуск мониторинга
nohup python bot_monitor.py monitor > monitor_daemon.log 2>&1 &
```

### 3. ПРОВЕРКА СТАТУСА
```bash
python bot_monitor.py status
ps aux | grep -E "(fixed_bot|bot_monitor)" | grep -v grep
```

### 4. АВТОЗАПУСК ПРИ ПЕРЕЗАГРУЗКЕ
```bash
chmod +x auto_start.sh
# Добавить в crontab: @reboot /workspace/bot/auto_start.sh
```

## ОСНОВНЫЕ КОМАНДЫ МОНИТОРИНГА

- `python bot_monitor.py start` - Запуск бота
- `python bot_monitor.py stop` - Остановка бота  
- `python bot_monitor.py restart` - Перезапуск бота
- `python bot_monitor.py status` - Проверка статуса
- `python bot_monitor.py monitor` - Запуск мониторинга

## ФАЙЛЫ ЛОГОВ

- `monitor.log` - Основной лог мониторинга
- `monitor_daemon.log` - Лог демона мониторинга
- `autostart.log` - Лог автозапуска

## В КРИТИЧЕСКИХ СЛУЧАЯХ

Если ничего не помогает - перезапустите все принудительно:
```bash
pkill -f "bot_monitor"
pkill -f "fixed_bot"
bash auto_start.sh
```

**ВРЕМЯ СОЗДАНИЯ:** $(date)
**ВЕРСИЯ:** 1.0 - Система надежного автовосстановления