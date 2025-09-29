import logging
import asyncio
import signal
import sys
import json
import os
import re
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from telegram.error import TelegramError, NetworkError, TimedOut
import httpx
from datetime import datetime

# Добавляем путь к backend модулям
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'backend'))

from config import *

# Константы
ACTIVE_ORDERS_FILE = "active_orders.json"

# Настройка детального логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO,
    handlers=[
        logging.FileHandler('bot.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

# Функции для работы с заказами
def get_next_order_id():
    """Получить следующий ID заказа"""
    try:
        if os.path.exists('order_counter.txt'):
            with open('order_counter.txt', 'r') as f:
                counter = int(f.read().strip())
        else:
            counter = 0
        
        counter += 1
        
        with open('order_counter.txt', 'w') as f:
            f.write(str(counter))
        
        return counter
    except Exception as e:
        logger.error(f"Ошибка при получении ID заказа: {e}")
        return 1

def save_order(order_id, user_id, username, first_name, message_text, ai_model="🍌 Nano Banana", photo_file_id=None):
    """Сохранить заказ в активные"""
    try:
        orders = get_active_orders()
        
        orders[str(order_id)] = {
            "user_id": user_id,
            "username": username,
            "first_name": first_name,
            "message_text": message_text,
            "ai_model": ai_model,
            "photo_file_id": photo_file_id,
            "created_at": datetime.now().isoformat(),
            "status": "active"
        }
        
        with open(ACTIVE_ORDERS_FILE, 'w', encoding='utf-8') as f:
            json.dump(orders, f, ensure_ascii=False, indent=2)
        
        logger.info(f"Заказ #{order_id} сохранен для пользователя {user_id}")
        return True
    except Exception as e:
        logger.error(f"Ошибка при сохранении заказа: {e}")
        return False

def get_active_orders():
    """Получить список активных заказов"""
    try:
        if os.path.exists(ACTIVE_ORDERS_FILE):
            with open(ACTIVE_ORDERS_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {}
    except Exception as e:
        logger.error(f"Ошибка при загрузке заказов: {e}")
        return {}

def delete_order(order_id):
    """Удалить заказ из активных"""
    try:
        orders = get_active_orders()
        
        if str(order_id) in orders:
            del orders[str(order_id)]
            
            # Сохраняем обновленный список
            with open(ACTIVE_ORDERS_FILE, 'w', encoding='utf-8') as f:
                json.dump(orders, f, ensure_ascii=False, indent=2)
            
            logger.info(f"Заказ #{order_id} удален из активных")
            return True
        else:
            logger.warning(f"Заказ #{order_id} не найден для удаления")
            return False
    except Exception as e:
        logger.error(f"Ошибка при удалении заказа: {e}")
        return False

class OrderBot:
    def __init__(self, bot_token: str, api_base_url: str):
        self.bot_token = bot_token
        self.api_base_url = api_base_url
        self.application = None
        self.running = False
        
    def setup_handlers(self):
        """Настройка обработчиков команд и сообщений"""
        # Регистрируем обработчики команд
        self.application.add_handler(CommandHandler("start", self.start_command))
        self.application.add_handler(CommandHandler("help", self.help_command))
        self.application.add_handler(CommandHandler("list_orders", self.list_orders_command))
        
        # Динамические обработчики для delete_ и reply_
        self.application.add_handler(MessageHandler(
            filters.TEXT & filters.Regex(r'^/delete_\d+$'),
            self.delete_order_command
        ))
        
        self.application.add_handler(MessageHandler(
            filters.TEXT & filters.Regex(r'^/reply_\d+'),
            self.reply_command
        ))
        
        # Обработчик для всех текстовых сообщений (кроме команд)
        self.application.add_handler(MessageHandler(
            filters.TEXT & ~filters.COMMAND, 
            self.handle_message
        ))
        
        # Обработчик для фотографий
        self.application.add_handler(MessageHandler(
            filters.PHOTO,
            self.handle_photo
        ))
        
        # Обработчик ошибок
        self.application.add_error_handler(self.error_handler)
        
        logger.info("Обработчики команд настроены")
        
    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработка команды /start"""
        user = update.effective_user
        logger.info(f"Получена команда /start от пользователя {user.id} (@{user.username})")
        
        try:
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
            
        except Exception as e:
            logger.error(f"Ошибка при отправке приветственного сообщения: {e}")
            await self.send_error_message(update)
            
    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработка команды /help"""
        user = update.effective_user
        logger.info(f"Получена команда /help от пользователя {user.id}")
        
        try:
            if user.id == ADMIN_ID:
                help_message = (
                    "🤖 Команды администратора:\n\n"
                    "🔹 /start - Показать приветствие\n"
                    "🔹 /help - Показать эту справку\n"
                    "🔹 /list_orders - Показать активные заказы\n"
                    "🔹 /delete_[ID] - Удалить заказ (например: /delete_123)\n"
                    "🔹 /reply_[user_id] - Ответить пользователю фото\n\n"
                    "📝 Для ответа пользователю:\n"
                    "1. Используйте /reply_[user_id]\n"
                    "2. Отправьте фото в следующем сообщении\n\n"
                    "⚡ Просто отправьте текст для создания нового заказа"
                )
            else:
                help_message = (
                    "🎨 Инструкция по использованию:\n\n"
                    "1️⃣ Отправьте мне описание изображения\n"
                    "2️⃣ Дождитесь подтверждения заказа\n"
                    "3️⃣ Получите готовое изображение\n\n"
                    "📝 Примеры запросов:\n"
                    "• \"Кот в космосе среди звезд\"\n"
                    "• \"Закат на берегу моря в стиле импрессионизма\"\n"
                    "• \"Фантастический город будущего\"\n\n"
                    "⚡ Просто отправьте текст и ваш заказ будет обработан!"
                )
            
            await update.message.reply_text(help_message)
            logger.info(f"Отправлена справка пользователю {user.id}")
            
        except Exception as e:
            logger.error(f"Ошибка при отправке справки: {e}")
            await self.send_error_message(update)

    async def list_orders_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Показать список активных заказов (только для администратора)"""
        if update.effective_user.id != ADMIN_ID:
            await update.message.reply_text("❌ У вас нет прав для использования этой команды")
            return
        
        try:
            orders = get_active_orders()
            
            if not orders:
                await update.message.reply_text("📝 Активных заказов нет")
                return
            
            # Отправляем заголовок
            await update.message.reply_text(f"📋 Активных заказов: {len(orders)}")
            
            # Отправляем каждый заказ отдельным сообщением
            for order_id, order_data in orders.items():
                created_time = datetime.fromisoformat(order_data['created_at']).strftime('%d.%m.%Y %H:%M')
                ai_model = order_data.get('ai_model', 'Не указана')
                
                # Обрезаем текст заказа если он слишком длинный для caption
                message_text = order_data['message_text']
                max_message_length = 800  # Оставляем место для остального текста
                
                if len(message_text) > max_message_length:
                    message_text = message_text[:max_message_length] + "..."
                
                order_message = (
                    f"🆔 Заказ #{order_id}\n"
                    f"👤 {order_data['first_name']} (@{order_data['username']})\n"
                    f"🕒 {created_time}\n"
                    f"🎯 Модель: {ai_model}\n\n"
                    f"📝 Запрос:\n{message_text}\n\n"
                    f"🗑 Удалить: /delete_{order_id}\n"
                    f"💬 Ответить: /reply_{order_data['user_id']}"
                )
                
                # Проверяем общую длину caption (лимит Telegram - 1024 символа)
                if len(order_message) > 1020:
                    # Если все еще слишком длинный, обрезаем еще больше
                    available_length = 600
                    message_text = order_data['message_text'][:available_length] + "..."
                    
                    order_message = (
                        f"🆔 Заказ #{order_id}\n"
                        f"👤 {order_data['first_name']} (@{order_data['username']})\n"
                        f"🕒 {created_time}\n"
                        f"🎯 Модель: {ai_model}\n\n"
                        f"📝 Запрос:\n{message_text}\n\n"
                        f"🗑 Удалить: /delete_{order_id}\n"
                        f"💬 Ответить: /reply_{order_data['user_id']}"
                    )
                
                # Если есть приложенное фото, отправляем его
                if order_data.get('photo_file_id'):
                    await update.message.reply_photo(
                        photo=order_data['photo_file_id'],
                        caption=order_message
                    )
                else:
                    await update.message.reply_text(order_message)
                
        except Exception as e:
            logger.error(f"Ошибка при получении списка заказов: {e}")
            await update.message.reply_text(f"❌ Ошибка при получении списка заказов: {e}")

    async def delete_order_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Удалить заказ по ID (только для администратора)"""
        if update.effective_user.id != ADMIN_ID:
            await update.message.reply_text("❌ У вас нет прав для использования этой команды")
            return
        
        try:
            # Извлекаем ID заказа из команды
            command_text = update.message.text
            order_id = command_text.split('_')[1]
            
            if delete_order(order_id):
                await update.message.reply_text(f"✅ Заказ #{order_id} удален")
                logger.info(f"Администратор удалил заказ #{order_id}")
            else:
                await update.message.reply_text(f"❌ Заказ #{order_id} не найден")
                
        except Exception as e:
            logger.error(f"Ошибка при удалении заказа: {e}")
            await update.message.reply_text(f"❌ Ошибка при удалении заказа: {e}")

    async def reply_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Ответить пользователю (только для администратора)"""
        if update.effective_user.id != ADMIN_ID:
            await update.message.reply_text("❌ У вас нет прав для использования этой команды")
            return
        
        try:
            # Извлекаем user_id из команды
            command_text = update.message.text
            user_id = int(command_text.split('_')[1].split()[0])
            
            await update.message.reply_text(
                f"📤 Готов отправить ответ пользователю {user_id}\n"
                "Отправьте фото в следующем сообщении"
            )
            
            # Сохраняем информацию о том, что следующее фото нужно переслать этому пользователю
            context.user_data['reply_to_user'] = user_id
            
        except Exception as e:
            logger.error(f"Ошибка при подготовке ответа: {e}")
            await update.message.reply_text(f"❌ Ошибка: {e}")
            
    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработка текстовых сообщений (создание заказов)"""
        user = update.effective_user
        message_text = update.message.text
        
        logger.info(f"Получено сообщение от пользователя {user.id} (@{user.username}): {message_text[:100]}")
        
        try:
            # Создаем новый заказ
            order_id = get_next_order_id()
            
            # Сохраняем заказ
            if save_order(
                order_id=order_id,
                user_id=user.id,
                username=user.username or "Без имени",
                first_name=user.first_name or "Пользователь",
                message_text=message_text
            ):
                # Отправляем подтверждение пользователю
                await update.message.reply_text(
                    f"✅ Ваш заказ №{order_id} принят в работу!\n"
                    f"Ожидайте результат в ближайшее время."
                )
                
                # Уведомляем администратора
                admin_message = (
                    f"🆕 НОВЫЙ ЗАКАЗ №{order_id}\n"
                    f"👤 Клиент: {user.first_name} (@{user.username})\n"
                    f"🆔 ID: {user.id}\n"
                    f"📝 Запрос: {message_text[:200]}\n"
                    f"📅 Время: {datetime.now().strftime('%d.%m.%Y %H:%M')}\n\n"
                    f"💬 Ответить: /reply_{user.id}"
                )
                
                await context.bot.send_message(
                    chat_id=ADMIN_ID,
                    text=admin_message
                )
                
                logger.info(f"Заказ №{order_id} создан для пользователя {user.id}")
            else:
                await update.message.reply_text("❌ Ошибка при создании заказа. Попробуйте позже.")
                
        except Exception as e:
            logger.error(f"Ошибка при обработке сообщения: {e}")
            await self.send_error_message(update)

    async def handle_photo(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработка фотографий"""
        user = update.effective_user
        
        try:
            # Проверяем, нужно ли переслать фото пользователю
            if 'reply_to_user' in context.user_data and user.id == ADMIN_ID:
                target_user_id = context.user_data['reply_to_user']
                
                # Пересылаем фото пользователю
                await context.bot.send_photo(
                    chat_id=target_user_id,
                    photo=update.message.photo[-1].file_id,
                    caption="🎨 Ваш заказ готов! Вот результат:"
                )
                
                # Также пересылаем в чат (если настроен)
                if FORWARD_CHAT_ID:
                    await context.bot.send_photo(
                        chat_id=FORWARD_CHAT_ID,
                        photo=update.message.photo[-1].file_id,
                        caption=f"📤 Результат отправлен пользователю {target_user_id}"
                    )
                
                await update.message.reply_text(f"✅ Фото отправлено пользователю {target_user_id}")
                
                # Очищаем состояние
                del context.user_data['reply_to_user']
                
            else:
                # Обычная обработка фото от пользователя (создание заказа)
                order_id = get_next_order_id()
                photo_file_id = update.message.photo[-1].file_id
                caption = update.message.caption or "Обработка фото"
                
                # Сохраняем заказ с фото
                if save_order(
                    order_id=order_id,
                    user_id=user.id,
                    username=user.username or "Без имени",
                    first_name=user.first_name or "Пользователь",
                    message_text=caption,
                    photo_file_id=photo_file_id
                ):
                    await update.message.reply_text(
                        f"✅ Ваш заказ №{order_id} с фото принят в работу!"
                    )
                    
                    # Уведомляем администратора
                    admin_message = (
                        f"🆕 НОВЫЙ ЗАКАЗ №{order_id} (с фото)\n"
                        f"👤 Клиент: {user.first_name} (@{user.username})\n"
                        f"🆔 ID: {user.id}\n"
                        f"📝 Запрос: {caption}\n"
                        f"📅 Время: {datetime.now().strftime('%d.%m.%Y %H:%M')}\n\n"
                        f"💬 Ответить: /reply_{user.id}"
                    )
                    
                    await context.bot.send_photo(
                        chat_id=ADMIN_ID,
                        photo=photo_file_id,
                        caption=admin_message
                    )
                    
                    logger.info(f"Заказ №{order_id} с фото создан для пользователя {user.id}")
                    
        except Exception as e:
            logger.error(f"Ошибка при обработке фото: {e}")
            await self.send_error_message(update)
            
    async def send_error_message(self, update: Update):
        """Отправка сообщения об ошибке"""
        try:
            await update.message.reply_text(
                "❌ Произошла ошибка при обработке запроса. "
                "Попробуйте позже или обратитесь к администратору."
            )
        except Exception as e:
            logger.error(f"Не удалось отправить сообщение об ошибке: {e}")
            
    async def error_handler(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик ошибок"""
        logger.error(f"Ошибка в обработчике: {context.error}")
        
        if update and update.message:
            await self.send_error_message(update)
            
    async def run(self):
        """Запуск бота"""
        try:
            # Создаем приложение
            self.application = Application.builder().token(self.bot_token).build()
            
            # Настраиваем обработчики
            self.setup_handlers()
            
            self.running = True
            logger.info("Запуск Telegram бота...")
            
            # Запускаем бота
            await self.application.run_polling(drop_pending_updates=True)
            
        except Exception as e:
            logger.error(f"Критическая ошибка при запуске бота: {e}")
            self.running = False
            raise

    def stop(self):
        """Остановка бота"""
        self.running = False
        if self.application:
            self.application.stop_running()

# Функция для получения экземпляра бота (для API)
def get_bot_instance():
    """Получить экземпляр бота"""
    try:
        return OrderBot(TELEGRAM_BOT_TOKEN, API_BASE_URL)
    except Exception as e:
        logger.error(f"Ошибка при создании экземпляра бота: {e}")
        return None

# Основная функция запуска
async def main():
    """Основная функция"""
    bot = OrderBot(TELEGRAM_BOT_TOKEN, API_BASE_URL)
    
    # Обработка сигналов для корректного завершения
    def signal_handler(signum, frame):
        logger.info(f"Получен сигнал {signum}. Завершение работы...")
        bot.stop()
        sys.exit(0)
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    try:
        await bot.run()
    except KeyboardInterrupt:
        logger.info("Получен сигнал прерывания. Завершение работы...")
    except Exception as e:
        logger.error(f"Критическая ошибка: {e}")
    finally:
        bot.stop()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Бот остановлен пользователем")
    except Exception as e:
        logger.error(f"Критическая ошибка при запуске: {e}")