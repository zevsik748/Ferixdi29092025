import logging
import asyncio
import re
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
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

# Словарь для хранения состояний ожидания фото от админа
waiting_for_photo = {}  # {admin_id: user_id_to_reply}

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

async def handle_reply_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка команд /reply_[user_id] от администратора"""
    user = update.effective_user
    message_text = update.message.text
    
    logger.info(f"🎯 ПОЛУЧЕНА КОМАНДА REPLY от {user.id}: {message_text}")
    
    # Проверяем права администратора
    if user.id != ADMIN_ID:
        await update.message.reply_text("❌ У вас нет прав для использования этой команды")
        logger.info(f"❌ Отказано в доступе пользователю {user.id}")
        return
    
    try:
        # Парсим команду с помощью регулярного выражения - теперь БЕЗ текста
        match = re.match(r'^/reply_(\d+)$', message_text.strip())
        
        if not match:
            await update.message.reply_text(
                "❌ Неверный формат команды!\n"
                "Используйте: /reply_[user_id]\n"
                "Например: /reply_123456789\n"
                "Затем отправьте фото следующим сообщением"
            )
            return
            
        target_user_id = int(match.group(1))
        
        # Запоминаем что ждем фото для этого пользователя
        waiting_for_photo[user.id] = target_user_id
        
        await update.message.reply_text(
            f"✅ Готов к получению фото для пользователя {target_user_id}\n"
            f"📸 Отправьте фото следующим сообщением"
        )
        
        logger.info(f"Ждем фото для пользователя {target_user_id}")
        
    except ValueError as e:
        logger.error(f"Неверный ID пользователя: {e}")
        await update.message.reply_text("❌ Неверный ID пользователя в команде")
    except Exception as e:
        logger.error(f"Ошибка при обработке команды reply: {e}")
        await update.message.reply_text(f"❌ Ошибка: {e}")

async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка фото от администратора"""
    user = update.effective_user
    
    # Проверяем права администратора
    if user.id != ADMIN_ID:
        return
    
    # Проверяем, ждем ли мы фото от этого админа
    if user.id not in waiting_for_photo:
        await update.message.reply_text("❌ Сначала отправьте команду /reply_[user_id]")
        return
    
    target_user_id = waiting_for_photo[user.id]
    logger.info(f"📸 Получено фото от админа для пользователя {target_user_id}")
    
    try:
        # Пересылаем фото пользователю
        await context.bot.send_photo(
            chat_id=target_user_id,
            photo=update.message.photo[-1].file_id,  # Берем фото наибольшего размера
            caption="📦 Ваш заказ готов!"
        )
        
        # Подтверждение администратору
        await update.message.reply_text(f"✅ Фото успешно отправлено пользователю {target_user_id}")
        logger.info(f"✅ Фото успешно отправлено пользователю {target_user_id}")
        
        # Убираем из очереди ожидания
        del waiting_for_photo[user.id]
        
    except Exception as e:
        logger.error(f"Ошибка при отправке фото: {e}")
        await update.message.reply_text(f"❌ Ошибка при отправке фото: {e}")

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка обычных текстовых сообщений (заказы)"""
    user = update.effective_user
    message_text = update.message.text
    
    # Если это админ и он в состоянии ожидания фото, но прислал текст
    if user.id == ADMIN_ID and user.id in waiting_for_photo:
        await update.message.reply_text(
            "❌ Ожидается фото, а не текст!\n"
            "📸 Отправьте фото или отмените командой /cancel"
        )
        return
    
    logger.info(f"Получено сообщение от {user.id}: {message_text}")
    
    try:
        # Получаем следующий номер заказа
        order_number = get_next_order_number()
        
        # Отправляем подтверждение клиенту
        await update.message.reply_text(f"✅ Ваш заказ №{order_number} принят в работу! Ожидайте результат.")
        
        # Отправляем промпт админу
        await context.bot.send_message(
            chat_id=ADMIN_ID,
            text=message_text
        )
        
        # Отправляем инструкцию админу (НОВЫЙ ФОРМАТ)
        instruction_message = f"""📋 ЗАКАЗ №{order_number}
👤 @{user.username or user.first_name or 'Неизвестный'} (ID: {user.id})

🔄 Чтобы отправить фото пользователю:
1. Отправьте: /reply_{user.id}
2. Затем отправьте фото следующим сообщением"""
        
        await context.bot.send_message(
            chat_id=ADMIN_ID,
            text=instruction_message
        )
        
        logger.info(f"Заказ №{order_number} создан для пользователя {user.id}")
        
    except Exception as e:
        logger.error(f"Ошибка обработки сообщения: {e}")
        await update.message.reply_text("Произошла ошибка. Попробуйте позже.")

async def cancel_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Отмена ожидания фото"""
    user = update.effective_user
    
    if user.id != ADMIN_ID:
        return
    
    if user.id in waiting_for_photo:
        target_user_id = waiting_for_photo[user.id]
        del waiting_for_photo[user.id]
        await update.message.reply_text(f"❌ Отмена отправки фото для пользователя {target_user_id}")
        logger.info(f"Отменена отправка фото для пользователя {target_user_id}")
    else:
        await update.message.reply_text("❌ Нет активных операций для отмены")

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
    logger.info("🚀 Запуск Telegram бота...")
    
    # Создаем приложение
    application = Application.builder().token(TELEGRAM_BOT_TOKEN).build()
    
    # Добавляем обработчики команд
    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("cancel", cancel_command))
    
    # Обработчик команд reply с использованием regex фильтра
    reply_pattern = re.compile(r'^/reply_\d+$')  # Убрали требование текста после команды
    
    class ReplyFilter(filters.BaseFilter):
        def filter(self, message):
            if not message.text:
                return False
            return bool(reply_pattern.match(message.text))
    
    application.add_handler(MessageHandler(
        ReplyFilter(),
        handle_reply_command
    ))
    
    # Обработчик фото (ТОЛЬКО от админа)
    application.add_handler(MessageHandler(
        filters.PHOTO,
        handle_photo
    ))
    
    # Обработчик для всех остальных текстовых сообщений (заказы)
    application.add_handler(MessageHandler(
        filters.TEXT & ~filters.COMMAND, 
        handle_message
    ))
    
    # Добавляем обработчик ошибок
    application.add_error_handler(error_handler)
    
    logger.info("✅ Обработчики настроены, запускаем polling...")
    
    # Запускаем бота
    await application.run_polling()

if __name__ == "__main__":
    import nest_asyncio
    nest_asyncio.apply()
    asyncio.run(main())