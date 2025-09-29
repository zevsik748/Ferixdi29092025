#!/usr/bin/env python3
"""
Прямой тест бота - отправка сообщения админу
"""

import asyncio
from telegram import Bot

TOKEN = "8369959475:AAEc7g_jRX-Up9qltF-vvbhG1OLotOWZIls"
ADMIN_ID = 7652146415

async def test_send_message():
    """Тест отправки сообщения"""
    bot = Bot(token=TOKEN)
    
    test_message = """🧪 ТЕСТ ОТПРАВКИ СООБЩЕНИЙ

✅ Этот бот РАБОТАЕТ!
✅ Может отправлять сообщения
✅ Подключение к API успешное

🔥 Если вы получили это сообщение - БОТ ПОЛНОСТЬЮ ФУНКЦИОНАЛЕН!

Время теста: ПРЯМО СЕЙЧАС"""
    
    try:
        result = await bot.send_message(
            chat_id=ADMIN_ID, 
            text=test_message
        )
        print(f"✅ СООБЩЕНИЕ ОТПРАВЛЕНО УСПЕШНО!")
        print(f"   Message ID: {result.message_id}")
        print(f"   Chat ID: {result.chat.id}")
        
        # Получим информацию о боте
        me = await bot.get_me()
        print(f"✅ БОТ АКТИВЕН: @{me.username}")
        
        return True
        
    except Exception as e:
        print(f"❌ ОШИБКА: {e}")
        return False

if __name__ == "__main__":
    print("🧪 ПРЯМОЙ ТЕСТ ОТПРАВКИ СООБЩЕНИЙ...")
    result = asyncio.run(test_send_message())
    
    if result:
        print("🎉 БОТ РАБОТАЕТ ИДЕАЛЬНО!")
    else:
        print("❌ ПРОБЛЕМЫ С БОТОМ!")