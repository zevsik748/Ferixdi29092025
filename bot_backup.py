import logging
import asyncio
import signal
import sys
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from telegram.error import TelegramError, NetworkError, TimedOut
import httpx
from datetime import datetime
import os

# Добавляем путь к backend модулям
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'backend'))

from config import *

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
        
        # Обработчик для всех текстовых сообщений (кроме команд)
        self.application.add_handler(MessageHandler(
            filters.TEXT & ~filters.COMMAND, 
            self.handle_message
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
            
        except Exception as e:
            logger.error(f"Ошибка при отправке справки: {e}")
            await self.send_error_message(update)
        
    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработка текстовых сообщений"""
        user = update.effective_user
        message_text = update.message.text
        
        try:
            # Временно создаем простой номер заказа
            import random
            order_number = random.randint(1000, 9999)
            
            # Отправляем подтверждение клиенту
            await update.message.reply_text(f"✅ Ваш заказ №{order_number} принят в работу! Ожидайте результат.")
            
            # Уведомляем администратора
            admin_message = f"""🆕 НОВЫЙ ЗАКАЗ №{order_number}
👤 Клиент: @{user.username or user.first_name or 'Неизвестный'} (ID: {user.id})
📝 Запрос: {message_text}
📅 Время: {datetime.now().strftime('%d.%m.%Y %H:%M')}"""
            
            await self.application.bot.send_message(
                chat_id=ADMIN_ID,
                text=admin_message
            )
            
            logger.info(f"Заказ №{order_number} создан для пользователя {user.id}")
            
        except Exception as e:
            logger.error(f"Ошибка обработки сообщения: {e}")
            await update.message.reply_text("Произошла ошибка. Попробуйте позже.")
            
    async def create_order(self, client_id: str, client_username: str, request_text: str):
        """Создание нового заказа через API"""
        async with httpx.AsyncClient() as client:
            try:
                response = await client.post(
                    f"{self.api_base_url}/orders/",
                    json={
                        "client_id": client_id,
                        "client_username": client_username,
                        "request_text": request_text
                    }
                )
                if response.status_code == 200:
                    return response.json()
            except Exception as e:
                logger.error(f"Error creating order: {e}")
            return None
            
    async def notify_admin_new_order(self, order, user):
        """Уведомление администратора о новом заказе"""
        username = f"@{user.username}" if user.username else user.first_name or "Неизвестный"
        created_time = datetime.fromisoformat(order["created_at"].replace('Z', '+00:00'))
        
        admin_message = MESSAGES["admin_new_order"].format(
            order["order_number"],
            username,
            user.id,
            order["request_text"],
            created_time.strftime("%d.%m.%Y %H:%M")
        )
        
        try:
            await self.application.bot.send_message(
                chat_id=ADMIN_ID,
                text=admin_message
            )
        except Exception as e:
            logger.error(f"Error notifying admin: {e}")
            
    async def send_result_to_client(self, client_id: str, order_number: int, file_path: str):
        """Отправка результата клиенту"""
        try:
            # Определяем тип файла
            file_extension = os.path.splitext(file_path)[1].lower()
            # Используем абсолютный путь от backend/uploads/
            base_dir = os.path.dirname(os.path.abspath(__file__))
            full_file_path = os.path.join(base_dir, "..", "backend", "uploads", file_path)
            full_file_path = os.path.abspath(full_file_path)
            
            logger.info(f"Отправка файла {full_file_path} клиенту {client_id}")
            
            # Проверяем существование файла
            if not os.path.exists(full_file_path):
                logger.error(f"Файл не найден: {full_file_path}")
                return
            
            # Отправляем сообщение о готовности заказа
            await self.application.bot.send_message(
                chat_id=int(client_id),
                text=MESSAGES["order_completed"].format(order_number)
            )
            
            # Отправляем файл
            with open(full_file_path, 'rb') as file:
                if file_extension in ['.jpg', '.jpeg', '.png', '.gif', '.webp']:
                    await self.application.bot.send_photo(
                        chat_id=int(client_id),
                        photo=file
                    )
                elif file_extension in ['.mp4', '.mov', '.avi']:
                    await self.application.bot.send_video(
                        chat_id=int(client_id),
                        video=file
                    )
                else:
                    await self.application.bot.send_document(
                        chat_id=int(client_id),
                        document=file
                    )
                    
            logger.info(f"Файл успешно отправлен клиенту {client_id}")
                    
            # Уведомляем администратора о доставке
            await self.notify_admin_order_delivered(order_number, client_id)
            
        except Exception as e:
            logger.error(f"Ошибка при отправке результата клиенту: {e}")
            
    async def notify_admin_order_delivered(self, order_number: int, client_id: str):
        """Уведомление администратора о доставке заказа"""
        try:
            # Получаем информацию о пользователе
            user_info = await self.application.bot.get_chat(int(client_id))
            username = f"@{user_info.username}" if user_info.username else user_info.first_name or "Неизвестный"
            
            admin_message = MESSAGES["admin_order_delivered"].format(
                order_number,
                username,
                client_id
            )
            
            await self.application.bot.send_message(
                chat_id=ADMIN_ID,
                text=admin_message
            )
        except Exception as e:
            logger.error(f"Error notifying admin about delivery: {e}")
    async def send_error_message(self, update: Update):
        """Отправка сообщения об ошибке"""
        try:
            await update.message.reply_text(MESSAGES["error"])
        except Exception as e:
            logger.error(f"Ошибка при отправке сообщения об ошибке: {e}")

    async def error_handler(self, update: object, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик ошибок"""
        logger.error(f"Ошибка в боте: {context.error}")
        
        # Если есть update, пытаемся ответить пользователю
        if isinstance(update, Update) and update.effective_message:
            try:
                await update.effective_message.reply_text(MESSAGES["error"])
            except Exception:
                pass
                
    async def run(self):
        """Запуск бота"""
        logger.info("Запуск Telegram бота...")
        
        # Создаем application
        self.application = Application.builder().token(self.bot_token).build()
        
        # Настраиваем обработчики
        self.setup_handlers()
        
        await self.application.initialize()
        await self.application.start()
        await self.application.updater.start_polling()
        
        # Отмечаем, что бот работает
        self.running = True
        logger.info("Бот запущен и готов к работе!")
        
        # Ожидаем сигнал останова
        try:
            while self.running:
                await asyncio.sleep(1)
        except KeyboardInterrupt:
            logger.info("Остановка бота...")
        finally:
            await self.application.stop()
            
# Глобальный экземпляр бота для использования в API
bot_instance = None

def get_bot_instance():
    global bot_instance
    if bot_instance is None and TELEGRAM_BOT_TOKEN:
        bot_instance = OrderBot(TELEGRAM_BOT_TOKEN, API_BASE_URL)
        # Инициализируем application для API сразу
        if bot_instance and not bot_instance.application:
            try:
                bot_instance.application = Application.builder().token(TELEGRAM_BOT_TOKEN).build()
                logger.info("Бот инициализирован для работы с API")
            except Exception as e:
                logger.error(f"Ошибка инициализации бота: {e}")
    return bot_instance

if __name__ == "__main__":
    if not TELEGRAM_BOT_TOKEN:
        logger.error("Не указан TELEGRAM_BOT_TOKEN. Установите переменную окружения.")
        exit(1)
        
    bot = OrderBot(TELEGRAM_BOT_TOKEN, API_BASE_URL)
    asyncio.run(bot.run())
