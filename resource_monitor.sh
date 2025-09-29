#!/bin/bash

# Мониторинг ресурсов системы
RESOURCE_LOG="resource_monitor.log"

log_resource() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1" >> $RESOURCE_LOG
}

# Проверяем использование памяти
MEMORY_USAGE=$(free | grep Mem | awk '{printf "%.1f", $3/$2 * 100.0}')
log_resource "💾 Использование памяти: ${MEMORY_USAGE}%"

# Проверяем использование диска
DISK_USAGE=$(df / | tail -1 | awk '{print $5}' | sed 's/%//')
log_resource "💿 Использование диска: ${DISK_USAGE}%"

# Проверяем количество процессов
PROCESS_COUNT=$(ps aux | wc -l)
log_resource "⚙️ Количество процессов: $PROCESS_COUNT"

# Если память более 90%, очищаем логи
if [ $(echo "$MEMORY_USAGE > 90" | bc -l 2>/dev/null || echo 0) -eq 1 ]; then
    log_resource "🧹 Очистка логов из-за высокого использования памяти"
    find . -name "*.log" -size +10M -exec truncate -s 1M {} \;
fi

# Если диск более 90%, очищаем старые логи
if [ "$DISK_USAGE" -gt 90 ]; then
    log_resource "🧹 Очистка старых логов из-за нехватки места"
    find . -name "*.log" -mtime +7 -delete
fi
