#!/usr/bin/env python3
"""
Система мониторинга и автоматического перезапуска Telegram бота
Использование: python bot_monitor.py [start|stop|restart|status|monitor]
"""

import os
import sys
import time
import signal
import psutil
import logging
import subprocess
from datetime import datetime
from pathlib import Path

# Конфигурация
BOT_DIR = Path("/workspace/bot")
BOT_FILE = "fixed_bot.py"
PYTHON_PATH = "/tmp/.venv/bin/python"
PID_FILE = BOT_DIR / "bot.pid"
LOG_FILE = BOT_DIR / "monitor.log"

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] %(levelname)s: %(message)s',
    handlers=[
        logging.FileHandler(LOG_FILE),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

class BotMonitor:
    def __init__(self):
        self.bot_pid = None
        self.load_pid()
    
    def load_pid(self):
        """Загружает PID бота из файла"""
        if PID_FILE.exists():
            try:
                with open(PID_FILE, 'r') as f:
                    self.bot_pid = int(f.read().strip())
            except (ValueError, FileNotFoundError):
                self.bot_pid = None
                if PID_FILE.exists():
                    PID_FILE.unlink()
    
    def save_pid(self, pid):
        """Сохраняет PID бота в файл"""
        self.bot_pid = pid
        with open(PID_FILE, 'w') as f:
            f.write(str(pid))
    
    def remove_pid(self):
        """Удаляет PID файл"""
        self.bot_pid = None
        if PID_FILE.exists():
            PID_FILE.unlink()
    
    def is_bot_running(self):
        """Проверяет, запущен ли бот"""
        if not self.bot_pid:
            return False
        
        try:
            process = psutil.Process(self.bot_pid)
            # Проверяем, что это действительно наш бот
            if 'fixed_bot.py' in ' '.join(process.cmdline()):
                return True
            else:
                self.remove_pid()
                return False
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            self.remove_pid()
            return False
    
    def kill_old_bots(self):
        """Убивает все старые процессы бота"""
        for proc in psutil.process_iter(['pid', 'cmdline']):
            try:
                cmdline = ' '.join(proc.info['cmdline'] or [])
                if 'python' in cmdline and 'fixed_bot.py' in cmdline:
                    logger.info(f"🔥 Убиваем старый процесс бота PID: {proc.info['pid']}")
                    proc.kill()
                    proc.wait(timeout=5)
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.TimeoutExpired):
                pass
    
    def start_bot(self):
        """Запускает бота"""
        logger.info("🚀 Запускаем бота...")
        
        # Убиваем старые процессы
        self.kill_old_bots()
        time.sleep(2)
        
        # Запускаем нового бота
        try:
            process = subprocess.Popen(
                [PYTHON_PATH, "-u", BOT_FILE],
                cwd=BOT_DIR,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True
            )
            
            # Сохраняем PID
            self.save_pid(process.pid)
            
            # Ждем немного и проверяем
            time.sleep(3)
            
            if self.is_bot_running():
                logger.info(f"✅ Бот успешно запущен с PID: {process.pid}")
                return True
            else:
                logger.error("❌ Ошибка запуска бота")
                return False
                
        except Exception as e:
            logger.error(f"💥 Критическая ошибка запуска: {e}")
            return False
    
    def stop_bot(self):
        """Останавливает бота"""
        logger.info("🛑 Останавливаем бота...")
        
        if self.is_bot_running():
            try:
                process = psutil.Process(self.bot_pid)
                process.terminate()
                process.wait(timeout=10)
            except (psutil.NoSuchProcess, psutil.TimeoutExpired):
                # Если не удалось остановить gracefully, убиваем принудительно
                try:
                    process = psutil.Process(self.bot_pid)
                    process.kill()
                except psutil.NoSuchProcess:
                    pass
        
        # Убиваем все оставшиеся процессы
        self.kill_old_bots()
        self.remove_pid()
        logger.info("🛑 Бот остановлен")
    
    def restart_bot(self):
        """Перезапускает бота"""
        logger.info("🔄 Перезапускаем бота...")
        self.stop_bot()
        time.sleep(2)
        return self.start_bot()
    
    def get_status(self):
        """Возвращает статус бота"""
        if self.is_bot_running():
            logger.info(f"📊 Статус: бот работает (PID: {self.bot_pid})")
            return True
        else:
            logger.info("📊 Статус: бот не запущен")
            return False
    
    def monitor(self):
        """Мониторинг бота с автоперезапуском"""
        logger.info("👁️ Начинаем мониторинг бота...")
        
        # Обработчик сигналов для корректного завершения
        def signal_handler(signum, frame):
            logger.info("🛑 Получен сигнал завершения, останавливаем мониторинг...")
            sys.exit(0)
        
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
        
        failure_count = 0
        max_failures = 5
        
        while True:
            try:
                if not self.is_bot_running():
                    logger.warning("⚠️ Бот не запущен! Попытка перезапуска...")
                    
                    if self.start_bot():
                        logger.info("🔄 Бот успешно перезапущен")
                        failure_count = 0  # Сбрасываем счетчик при успешном запуске
                    else:
                        failure_count += 1
                        logger.error(f"💥 Не удалось перезапустить бота (попытка {failure_count}/{max_failures})")
                        
                        if failure_count >= max_failures:
                            logger.critical("🚨 Критическая ошибка: превышено максимальное количество попыток перезапуска!")
                            logger.critical("📧 Требуется вмешательство администратора!")
                            time.sleep(300)  # Ждем 5 минут перед сбросом счетчика
                            failure_count = 0
                        else:
                            time.sleep(60)  # Ждем 1 минуту перед следующей попыткой
                else:
                    logger.info("✅ Бот работает нормально")
                    failure_count = 0  # Сбрасываем счетчик при нормальной работе
                
                # Проверяем каждые 30 секунд
                time.sleep(30)
                
            except KeyboardInterrupt:
                logger.info("🛑 Мониторинг остановлен пользователем")
                break
            except Exception as e:
                logger.error(f"💥 Ошибка в мониторинге: {e}")
                time.sleep(10)

def main():
    monitor = BotMonitor()
    
    command = sys.argv[1] if len(sys.argv) > 1 else "monitor"
    
    if command == "start":
        logger.info("📋 Команда: запуск бота")
        monitor.start_bot()
    elif command == "stop":
        logger.info("📋 Команда: остановка бота")
        monitor.stop_bot()
    elif command == "restart":
        logger.info("📋 Команда: перезапуск бота")
        monitor.restart_bot()
    elif command == "status":
        monitor.get_status()
    elif command == "monitor":
        monitor.monitor()
    else:
        print("Использование: python bot_monitor.py {start|stop|restart|status|monitor}")
        print("  start   - запустить бота")
        print("  stop    - остановить бота")
        print("  restart - перезапустить бота")
        print("  status  - проверить статус")
        print("  monitor - запустить мониторинг (по умолчанию)")
        sys.exit(1)

if __name__ == "__main__":
    main()