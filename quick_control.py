#!/usr/bin/env python3
"""
Быстрое управление Telegram ботом
Использование: python quick_bot_control.py
"""

import subprocess
import sys
from pathlib import Path

BOT_DIR = Path("/workspace/bot")
PYTHON_PATH = "/tmp/.venv/bin/python"

def run_command(cmd):
    """Выполняет команду и возвращает результат"""
    try:
        result = subprocess.run(
            [PYTHON_PATH, "bot_monitor.py"] + cmd,
            cwd=BOT_DIR,
            capture_output=True,
            text=True,
            timeout=30
        )
        print(result.stdout)
        if result.stderr:
            print("Ошибки:", result.stderr)
        return result.returncode == 0
    except subprocess.TimeoutExpired:
        print("❌ Команда превысила время ожидания")
        return False
    except Exception as e:
        print(f"❌ Ошибка выполнения: {e}")
        return False

def main():
    print("🤖 Управление Telegram ботом")
    print("=" * 40)
    
    while True:
        print("\n📋 Доступные команды:")
        print("1. 🚀 Запустить бота")
        print("2. 🛑 Остановить бота")
        print("3. 🔄 Перезапустить бота")
        print("4. 📊 Проверить статус")
        print("5. 👁️ Запустить мониторинг")
        print("6. 📝 Показать логи")
        print("0. 🚪 Выход")
        
        choice = input("\n🎯 Выберите действие (0-6): ").strip()
        
        if choice == "0":
            print("👋 До свидания!")
            break
        elif choice == "1":
            print("🚀 Запуск бота...")
            run_command(["start"])
        elif choice == "2":
            print("🛑 Остановка бота...")
            run_command(["stop"])
        elif choice == "3":
            print("🔄 Перезапуск бота...")
            run_command(["restart"])
        elif choice == "4":
            print("📊 Проверка статуса...")
            run_command(["status"])
        elif choice == "5":
            print("👁️ Запуск мониторинга в фоне...")
            try:
                subprocess.Popen(
                    [PYTHON_PATH, "bot_monitor.py", "monitor"],
                    cwd=BOT_DIR,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    start_new_session=True
                )
                print("✅ Мониторинг запущен в фоне")
            except Exception as e:
                print(f"❌ Ошибка запуска мониторинга: {e}")
        elif choice == "6":
            print("📝 Последние 20 строк логов:")
            print("-" * 40)
            try:
                with open(BOT_DIR / "monitor.log", "r", encoding="utf-8") as f:
                    lines = f.readlines()
                    for line in lines[-20:]:
                        print(line.strip())
            except FileNotFoundError:
                print("❌ Файл логов не найден")
            except Exception as e:
                print(f"❌ Ошибка чтения логов: {e}")
        else:
            print("❌ Неверный выбор. Попробуйте снова.")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n👋 Программа прервана пользователем")
    except Exception as e:
        print(f"\n❌ Критическая ошибка: {e}")