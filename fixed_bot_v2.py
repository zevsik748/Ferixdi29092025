import logging
import asyncio
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes
from config import TELEGRAM_BOT_TOKEN, ADMIN_ID
import os

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Файл для хранения последнего номера заказа
ORDER_COUNTER_FILE = "order_counter.txt"

def get_next_order_number():
    """Получить следующий номер заказа"""
    try:
        if os.path.exists(ORDER_COUNTER_FILE):
            with open(ORDER_COUNTER_FILE, 'r') as f:
                last_number = int(f.read().strip())
        else:
            last_number = 0
        
        next_number = last_number + 1
        
        with open(ORDER_COUNTER_FILE, 'w') as f:
            f.write(str(next_number))
        
        return next_number
    except Exception as e:
        logger.error(f"Ошибка при получении номера заказа: {e}")
        # Fallback к текущему времени если что-то пошло не так
        from datetime import datetime
        return int(datetime.now().timestamp()) % 10000

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка команды /start"""
    user = update.effective_user
    logger.info(f"Получена команда /start от пользователя {user.id} (@{user.username})")
    
    welcome_message = (
        "🎨 Добро пожаловать в генератор изображений!\n\n"
        "Просто отправьте мне описание изображения, которое вы хотите создать, "
        "и я передам ваш заказ в работу.\n\n"
        "Например: \"Красивый закат над морем в стиле импрессионизма\"\n\n"
        "После создания изображения я автоматически пришлю его вам.\n\n"
        "Используйте /help для получения дополнительной информации."
    )
    
    await update.message.reply_text(welcome_message)
    logger.info(f"Отправлено приветственное сообщение пользователю {user.id}")

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка команды /help"""
    user = update.effective_user
    logger.info(f"Получена команда /help от пользователя {user.id}")
    
    help_message = (
        "📋 Как пользоваться ботом:\n\n"
        "1️⃣ Отправьте описание желаемого изображения\n"
        "2️⃣ Получите номер заказа\n"
        "3️⃣ Дождитесь готового результата\n\n"
        "💡 Советы:\n"
        "• Описывайте детально что хотите видеть\n"
        "• Указывайте стиль (реализм, мультяшный, акварель и т.д.)\n"
        "• Можно указать цветовую гамму\n\n"
        "⚡ Время выполнения: обычно до 24 часов\n\n"
        "🆘 Если возникли проблемы, обратитесь к администратору"
    )
    
    await update.message.reply_text(help_message)
    logger.info(f"Отправлено справочное сообщение пользователю {user.id}")

async def handle_admin_reply(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка ответов администратора пользователям"""
    if update.effective_user.id != ADMIN_ID:
        await update.message.reply_text("❌ У вас нет прав для использования этой команды")
        return
    
    message_text = update.message.text
    logger.info(f"Админ отправил команду reply: {message_text}")
    
    try:
        # Извлекаем user_id из команды
        parts = message_text.split(' ', 1)
        command_part = parts[0]  # /reply_123456
        
        # Проверяем формат команды
        if not command_part.startswith('/reply_'):
            await update.message.reply_text("❌ Неверный формат команды. Используйте: /reply_[user_id] [текст]")
            return
            
        user_id = int(command_part.split('_')[1])
        
        if len(parts) > 1:
            reply_text = parts[1]
            
            # Отправляем ответ пользователю
            await context.bot.send_message(
                chat_id=user_id,
                text=f"📦 Ваш заказ готов!\n\n{reply_text}"
            )
            
            # Подтверждение администратору
            await update.message.reply_text(f"✅ Ответ успешно отправлен пользователю {user_id}")
            logger.info(f"Ответ отправлен пользователю {user_id}")
        else:
            await update.message.reply_text("❌ Не указан текст ответа. Используйте: /reply_[user_id] [текст]")
            
    except ValueError as e:
        logger.error(f"Неверный ID пользователя: {e}")
        await update.message.reply_text("❌ Неверный ID пользователя в команде")
    except Exception as e:
        logger.error(f"Ошибка при отправке ответа: {e}")
        await update.message.reply_text(f"❌ Ошибка при отправке: {e}")

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка текстовых сообщений"""
    user = update.effective_user
    message_text = update.message.text
    
    logger.info(f"Получено сообщение от {user.id}: {message_text}")
    
    try:
        # Получаем следующий номер заказа
        order_number = get_next_order_number()
        
        # Отправляем подтверждение клиенту
        await update.message.reply_text(f"✅ Ваш заказ №{order_number} принят в работу! Ожидайте результат.")
        
        # Сообщение с промптом пользователя (чистый текст)
        await context.bot.send_message(
            chat_id=ADMIN_ID,
            text=message_text
        )
        
        # Инструкция как отвечать
        instruction_message = f"""📋 ЗАКАЗ №{order_number}
👤 @{user.username or user.first_name or 'Неизвестный'} (ID: {user.id})

🔄 Чтобы отправить ответ пользователю:
/reply_{user.id} [ваш ответ или файл]"""
        
        await context.bot.send_message(
            chat_id=ADMIN_ID,
            text=instruction_message
        )
        
        logger.info(f"Заказ №{order_number} создан для пользователя {user.id}")
        
    except Exception as e:
        logger.error(f"Ошибка обработки сообщения: {e}")
        await update.message.reply_text("Произошла ошибка. Попробуйте позже.")

async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик ошибок"""
    logger.error(f"Ошибка в боте: {context.error}")
    
    if isinstance(update, Update) and update.effective_message:
        try:
            await update.effective_message.reply_text("Произошла техническая ошибка. Попробуйте позже.")
        except Exception:
            pass

async def main():
    """Основная функция"""
    logger.info("Запуск Telegram бота...")
    
    # Создаем приложение
    application = Application.builder().token(TELEGRAM_BOT_TOKEN).build()
    
    # Добавляем обработчики команд
    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler("help", help_command))
    
    # Импортируем фильтры для обработки сообщений
    from telegram.ext import MessageHandler, filters
    import re
    
    # Создаем фильтр для команд reply_[user_id] с помощью регулярного выражения
    class ReplyCommandFilter(filters.BaseFilter):
        def filter(self, message):
            if not message.text:
                return False
            return bool(re.match(r'^/reply_\d+', message.text))
    
    reply_filter = ReplyCommandFilter()
    
    # Добавляем обработчик для команд reply_ (высший приоритет)
    application.add_handler(MessageHandler(
        reply_filter,
        handle_admin_reply
    ))
    
    # Обработчик для всех остальных текстовых сообщений (не команд)
    application.add_handler(MessageHandler(
        filters.TEXT & ~filters.COMMAND, 
        handle_message
    ))
    
    # Добавляем обработчик ошибок
    application.add_error_handler(error_handler)
    
    logger.info("Обработчики настроены, запускаем polling...")
    
    # Запускаем бота
    await application.run_polling()

if __name__ == "__main__":
    import nest_asyncio
    nest_asyncio.apply()
    asyncio.run(main())