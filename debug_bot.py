import logging
import asyncio
from telegram import Update
from telegram.ext import Application, MessageHandler, filters, ContextTypes
from config import TELEGRAM_BOT_TOKEN, ADMIN_ID

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

async def handle_all_messages(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик всех сообщений для отладки"""
    user = update.effective_user
    message_text = update.message.text
    
    logger.info(f"🔍 ПОЛУЧЕНО СООБЩЕНИЕ:")
    logger.info(f"   От пользователя: {user.id} (@{user.username})")
    logger.info(f"   Текст: '{message_text}'")
    logger.info(f"   Админ? {user.id == ADMIN_ID}")
    logger.info(f"   Starts with /reply_? {message_text.startswith('/reply_') if message_text else False}")
    
    # Если это команда reply от админа
    if user.id == ADMIN_ID and message_text and message_text.startswith('/reply_'):
        logger.info("🎯 ОБРАБАТЫВАЕМ КОМАНДУ REPLY")
        
        try:
            # Извлекаем user_id из команды
            parts = message_text.split(' ', 1)
            command_part = parts[0]  # /reply_123456
            user_id = int(command_part.split('_')[1])
            
            if len(parts) > 1:
                reply_text = parts[1]
                
                # Отправляем ответ пользователю
                await context.bot.send_message(
                    chat_id=user_id,
                    text=f"📦 Ваш заказ готов!\n\n{reply_text}"
                )
                
                # Подтверждение администратору
                await update.message.reply_text(f"✅ Ответ отправлен пользователю {user_id}")
                logger.info(f"✅ Ответ успешно отправлен пользователю {user_id}")
            else:
                await update.message.reply_text("❌ Не указан текст ответа")
                logger.info("❌ Не указан текст ответа")
                
        except Exception as e:
            logger.error(f"❌ Ошибка при отправке ответа: {e}")
            await update.message.reply_text(f"❌ Ошибка: {e}")
    else:
        await update.message.reply_text("📨 Сообщение получено")

async def main():
    """Основная функция"""
    logger.info("🚀 Запуск отладочного бота...")
    
    # Создаем приложение
    application = Application.builder().token(TELEGRAM_BOT_TOKEN).build()
    
    # Обработчик для всех текстовых сообщений
    application.add_handler(MessageHandler(
        filters.TEXT, 
        handle_all_messages
    ))
    
    logger.info("✅ Обработчики настроены, запускаем polling...")
    
    # Запускаем бота
    await application.run_polling()

if __name__ == "__main__":
    import nest_asyncio
    nest_asyncio.apply()
    asyncio.run(main())