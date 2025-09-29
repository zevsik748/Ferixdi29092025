#!/usr/bin/env python3
"""Прямой тест reply функции"""

import asyncio
from telegram import Bot
from config import TELEGRAM_BOT_TOKEN

async def direct_reply_test():
    """Прямо отправляем ответ пользователю минуя команды"""
    bot = Bot(token=TELEGRAM_BOT_TOKEN)
    
    # ID пользователя из логов
    user_id = 6913446846
    
    try:
        # Прямо отправляем сообщение пользователю
        await bot.send_message(
            chat_id=user_id,
            text="📦 ИСПРАВЛЕНИЕ: Ваш заказ готов!\n\nПример готового изображения - тест системы ответов работает! ✅"
        )
        print("✅ ТЕСТ ПРЯМОГО ОТВЕТА: Сообщение отправлено пользователю!")
        
    except Exception as e:
        print(f"❌ Ошибка прямого ответа: {e}")

if __name__ == "__main__":
    asyncio.run(direct_reply_test())