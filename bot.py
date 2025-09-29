import logging
import asyncio
import json
import os
from datetime import datetime
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, ContextTypes, filters, CallbackQueryHandler
from config import TELEGRAM_BOT_TOKEN, ADMIN_ID, FORWARD_CHAT_ID

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Файлы для хранения данных
ORDER_COUNTER_FILE = "order_counter.txt"
ACTIVE_ORDERS_FILE = "active_orders.json"

def get_next_order_number():
    """Получить следующий номер заказа"""
    try:
        if os.path.exists(ORDER_COUNTER_FILE):
            with open(ORDER_COUNTER_FILE, 'r') as f:
                last_number = int(f.read().strip())
        else:
            last_number = 1154764  # Стартуем с 1154765
        
        next_number = last_number + 1
        
        with open(ORDER_COUNTER_FILE, 'w') as f:
            f.write(str(next_number))
        
        return next_number
    except Exception as e:
        logger.error(f"Ошибка при получении номера заказа: {e}")
        return 1154765

def save_active_order(order_id, user_id, username, first_name, message_text, ai_model=None, photo_file_id=None):
    """Сохранить активный заказ"""
    try:
        # Загружаем существующие заказы
        if os.path.exists(ACTIVE_ORDERS_FILE):
            with open(ACTIVE_ORDERS_FILE, 'r', encoding='utf-8') as f:
                orders = json.load(f)
        else:
            orders = {}
        
        # Добавляем новый заказ
        orders[str(order_id)] = {
            'user_id': user_id,
            'username': username,
            'first_name': first_name,
            'message_text': message_text,
            'ai_model': ai_model,
            'photo_file_id': photo_file_id,
            'created_at': datetime.now().isoformat(),
            'status': 'active'
        }
        
        # Сохраняем обратно
        with open(ACTIVE_ORDERS_FILE, 'w', encoding='utf-8') as f:
            json.dump(orders, f, ensure_ascii=False, indent=2)
            
        logger.info(f"Заказ #{order_id} сохранен в активные заказы")
        
    except Exception as e:
        logger.error(f"Ошибка при сохранении заказа: {e}")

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
            return False
            
    except Exception as e:
        logger.error(f"Ошибка при удалении заказа: {e}")
        return False

def delete_orders_by_user_id(user_id):
    """Удалить все заказы пользователя из активных"""
    try:
        orders = get_active_orders()
        deleted_orders = []
        
        # Найти все заказы пользователя
        for order_id, order_data in list(orders.items()):
            if order_data['user_id'] == user_id:
                deleted_orders.append(order_id)
                del orders[order_id]
        
        if deleted_orders:
            # Сохраняем обновленный список
            with open(ACTIVE_ORDERS_FILE, 'w', encoding='utf-8') as f:
                json.dump(orders, f, ensure_ascii=False, indent=2)
            
            logger.info(f"Удалены заказы пользователя {user_id}: {deleted_orders}")
            return deleted_orders
        else:
            logger.info(f"У пользователя {user_id} нет активных заказов")
            return []
            
    except Exception as e:
        logger.error(f"Ошибка при удалении заказов пользователя {user_id}: {e}")
        return []

def get_user_orders(user_id):
    """Получить все заказы пользователя"""
    try:
        orders = get_active_orders()
        user_orders = []
        
        for order_id, order_data in orders.items():
            if order_data['user_id'] == user_id:
                user_orders.append({
                    'order_id': order_id,
                    'message_text': order_data['message_text'],
                    'username': order_data.get('username'),
                    'first_name': order_data.get('first_name')
                })
        
        return user_orders
        
    except Exception as e:
        logger.error(f"Ошибка при получении заказов пользователя {user_id}: {e}")
        return []

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /start"""
    user_id = update.effective_user.id
    
    if user_id == ADMIN_ID:
        # Сообщение для администратора с списком команд
        admin_message = (
            "👑 Добро пожаловать, Администратор!\n\n"
            "📋 Доступные команды:\n\n"
            "🔹 /list_orders - Показать активные заказы\n"
            "🔹 /delete_[ID] - Удалить заказ (например: /delete_1154766)\n"
            "🔹 /reply_[user_id] - Ответить пользователю\n"
            "🔹 Затем отправить фото или видео\n\n"
            "📝 Общие команды:\n"
            "🔹 /start - Показать это меню\n"
            "🔹 /help - Подробная справка\n\n"
            "ℹ️ Для получения дополнительной информации используйте /help"
        )
        await update.message.reply_text(admin_message)
    else:
        # Новое приветственное сообщение для пользователей с выбором AI модели
        welcome_message = (
            "Добро пожаловать!\n\n"
            "Это бот для генераций с помощью AI. Выбери модель для генерации:"
        )
        
        # Создаем клавиатуру с выбором моделей
        keyboard = [
            [InlineKeyboardButton("🍌 Nano Banana", callback_data="model_nano_banana")],
            [InlineKeyboardButton("📹 VEO3", callback_data="model_veo3")], 
            [InlineKeyboardButton("🎨 Midjourney", callback_data="model_midjourney")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text(welcome_message, reply_markup=reply_markup)

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /help"""
    user_id = update.effective_user.id
    
    if user_id == ADMIN_ID:
        # Помощь для администратора
        help_message = (
            "📋 Команды администратора:\n\n"
            "🔹 /list_orders - Показать активные заказы\n"
            "🔹 /delete_[ID] - Удалить заказ (например: /delete_1154766)\n"
            "🔹 /reply_[user_id] - Ответить пользователю\n"
            "🔹 Затем отправить фото или видео\n\n"
            "📝 Обычные команды:\n"
            "🔹 /start - Начать работу\n"
            "🔹 /help - Показать это сообщение"
        )
    else:
        # Помощь для обычных пользователей
        help_message = (
            "📋 Как использовать бота:\n\n"
            "1. Отправьте мне текст с вашим заказом\n"
            "2. Я передам ваш заказ администратору\n"
            "3. Администратор ответит вам\n\n"
            "Команды:\n"
            "/start - Начать работу\n"
            "/help - Показать это сообщение"
        )
    
    await update.message.reply_text(help_message)

async def handle_model_selection(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик выбора AI модели"""
    query = update.callback_query
    await query.answer()
    
    user_id = query.from_user.id
    
    # Определяем выбранную модель
    model_mapping = {
        "model_nano_banana": "🍌 Nano Banana",
        "model_veo3": "📹 VEO3", 
        "model_midjourney": "🎨 Midjourney"
    }
    
    selected_model = model_mapping.get(query.data, "Неизвестная модель")
    
    # Сохраняем выбранную модель в контексте пользователя
    if 'user_data' not in context.bot_data:
        context.bot_data['user_data'] = {}
    
    context.bot_data['user_data'][user_id] = {
        'selected_model': selected_model,
        'model_key': query.data
    }
    
    # Отправляем подтверждение выбора
    confirmation_message = (
        f"✅ Выбрана модель: {selected_model}\n\n"
        f"Теперь отправьте текстовый запрос для генерации!\n"
        f"📸 Вы также можете приложить 1 фото к вашему запросу."
    )
    
    await query.edit_message_text(confirmation_message)
    
    logger.info(f"Пользователь {user_id} выбрал модель: {selected_model}")

async def list_orders_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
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
        await update.message.reply_text("📋 Активные заказы:")
        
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
                f"🎯 Модель: {ai_model}\n"
                f"{message_text}\n"
                f"🗑 Удалить: /delete_{order_id}\n"
                f"💬 Ответить: /reply_{order_data['user_id']}"
            )
            
            # Проверяем общую длину caption (лимит Telegram - 1024 символа)
            if len(order_message) > 1020:
                # Если все еще слишком длинный, обрезаем еще больше
                available_length = 1020 - len(f"🎯 Модель: {ai_model}\n...\n🗑 Удалить: /delete_{order_id}\n💬 Ответить: /reply_{order_data['user_id']}")
                if available_length > 0:
                    message_text = order_data['message_text'][:available_length] + "..."
                else:
                    message_text = "Текст слишком длинный..."
                
                order_message = (
                    f"🎯 Модель: {ai_model}\n"
                    f"{message_text}\n"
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

async def delete_order_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Удалить заказ по ID (только для администратора)"""
    if update.effective_user.id != ADMIN_ID:
        await update.message.reply_text("❌ У вас нет прав для использования этой команды")
        return
    
    try:
        # Извлекаем order_id из команды /delete_123456
        command_text = update.message.text
        order_id = command_text.split('_')[1]
        
        if delete_order(order_id):
            await update.message.reply_text(
                f"✅ Заказ #{order_id} успешно удален из активных заказов!"
            )
            logger.info(f"Администратор удалил заказ #{order_id}")
        else:
            await update.message.reply_text(
                f"❌ Заказ #{order_id} не найден в активных заказах"
            )
        
    except (IndexError, ValueError):
        await update.message.reply_text(
            "❌ Неверный формат команды!\n"
            "Используйте: /delete_[order_id]\n"
            "Например: /delete_1154766"
        )
    except Exception as e:
        logger.error(f"Ошибка в delete_order_command: {e}")
        await update.message.reply_text(f"❌ Произошла ошибка: {e}")

async def handle_order(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка заказов от пользователей (не администратора)"""
    user_id = update.effective_user.id
    username = update.effective_user.username or "неизвестно"
    first_name = update.effective_user.first_name or "неизвестно"
    message_text = update.message.text
    
    # Проверяем, выбрана ли модель AI
    if 'user_data' not in context.bot_data or user_id not in context.bot_data['user_data']:
        # Если модель не выбрана, показываем клавиатуру выбора
        welcome_message = (
            "⚠️ Сначала выберите модель для генерации:\n\n"
            "Это бот для генераций с помощью AI. Выбери модель для генерации:"
        )
        
        keyboard = [
            [InlineKeyboardButton("🍌 Nano Banana", callback_data="model_nano_banana")],
            [InlineKeyboardButton("📹 VEO3", callback_data="model_veo3")], 
            [InlineKeyboardButton("🎨 Midjourney", callback_data="model_midjourney")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text(welcome_message, reply_markup=reply_markup)
        return
    
    # Получаем выбранную модель
    user_data = context.bot_data['user_data'][user_id]
    selected_model = user_data.get('selected_model', 'Не указана')
    
    # Получаем номер заказа
    order_number = get_next_order_number()
    
    # Сохраняем заказ в активные с указанием модели (без фото)
    save_active_order(order_number, user_id, username, first_name, message_text, selected_model)
    
    logger.info(f"Новый заказ #{order_number} от пользователя {user_id} с моделью {selected_model}")
    
    try:
        # Подтверждаем пользователю
        await update.message.reply_text(
            f"✅ Ваш промпт #{order_number} принят и сейчас будет сгенерирован с помощью {selected_model}!"
        )
        
        logger.info(f"Заказ #{order_number} успешно обработан")
        
    except Exception as e:
        logger.error(f"Ошибка при обработке заказа: {e}")
        await update.message.reply_text(
            "❌ Произошла ошибка при отправке заказа. Попробуйте позже."
        )

async def handle_user_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка фото от пользователей (не администратора) с промптом"""
    user_id = update.effective_user.id
    
    # Проверяем, что это не администратор
    if user_id == ADMIN_ID:
        return  # Фото от администратора обрабатывается в handle_photo_reply
    
    username = update.effective_user.username or "неизвестно"
    first_name = update.effective_user.first_name or "неизвестно"
    message_text = update.message.caption or "Без описания"  # Текст из подписи к фото
    
    # Проверяем, выбрана ли модель AI
    if 'user_data' not in context.bot_data or user_id not in context.bot_data['user_data']:
        # Если модель не выбрана, показываем клавиатуру выбора
        welcome_message = (
            "⚠️ Сначала выберите модель для генерации:\n\n"
            "Это бот для генераций с помощью AI. Выбери модель для генерации:"
        )
        
        keyboard = [
            [InlineKeyboardButton("🍌 Nano Banana", callback_data="model_nano_banana")],
            [InlineKeyboardButton("📹 VEO3", callback_data="model_veo3")], 
            [InlineKeyboardButton("🎨 Midjourney", callback_data="model_midjourney")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text(welcome_message, reply_markup=reply_markup)
        return
    
    # Получаем выбранную модель
    user_data = context.bot_data['user_data'][user_id]
    selected_model = user_data.get('selected_model', 'Не указана')
    
    # Получаем номер заказа
    order_number = get_next_order_number()
    
    # Получаем file_id фото в наивысшем разрешении
    photo = update.message.photo[-1]
    photo_file_id = photo.file_id
    
    # Сохраняем заказ в активные с указанием модели и фото
    save_active_order(order_number, user_id, username, first_name, message_text, selected_model, photo_file_id)
    
    logger.info(f"Новый заказ с фото #{order_number} от пользователя {user_id} с моделью {selected_model}")
    
    try:
        # Подтверждаем пользователю
        await update.message.reply_text(
            f"✅ Ваш промпт с фото #{order_number} принят и сейчас будет сгенерирован с помощью {selected_model}!"
        )
        
        logger.info(f"Заказ с фото #{order_number} успешно обработан")
        
    except Exception as e:
        logger.error(f"Ошибка при обработке заказа с фото: {e}")
        await update.message.reply_text(
            "❌ Произошла ошибка при отправке заказа. Попробуйте позже."
        )

async def handle_reply_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка команды /reply_[user_id] от администратора"""
    # Проверяем, что это администратор
    if update.effective_user.id != ADMIN_ID:
        await update.message.reply_text("❌ У вас нет прав для использования этой команды")
        return
    
    try:
        # Извлекаем user_id из команды /reply_123456
        command_text = update.message.text
        target_user_id = int(command_text.split('_')[1])
        
        # Сохраняем target_user_id в состоянии бота
        context.bot_data[ADMIN_ID] = {'target_user_id': target_user_id}
        
        await update.message.reply_text(
            f"✅ Готов принять фото или видео для пользователя {target_user_id}.\n"
            f"Отправьте фото или видео следующим сообщением!"
        )
        
        logger.info(f"Администратор выбрал пользователя {target_user_id} для ответа")
        
    except (IndexError, ValueError):
        await update.message.reply_text(
            "❌ Неверный формат команды!\n"
            "Используйте: /reply_[user_id]\n"
            "Например: /reply_123456789\n"
            "Затем отправьте фото или видео следующим сообщением!"
        )
    except Exception as e:
        logger.error(f"Ошибка в handle_reply_command: {e}")
        await update.message.reply_text(f"❌ Произошла ошибка: {e}")

async def handle_media_reply(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка фото или видео от администратора для пересылки пользователю"""
    # Проверяем, что это администратор
    if update.effective_user.id != ADMIN_ID:
        return
    
    # Проверяем, что есть сохраненный target_user_id
    if ADMIN_ID not in context.bot_data or 'target_user_id' not in context.bot_data[ADMIN_ID]:
        await update.message.reply_text(
            "❌ Сначала укажите пользователя командой /reply_[user_id]"
        )
        return
    
    try:
        target_user_id = context.bot_data[ADMIN_ID]['target_user_id']
        
        # Определяем тип медиа и получаем file_id
        media_type = None
        file_id = None
        
        if update.message.photo:
            # Получаем фото в наивысшем разрешении
            media_type = "photo"
            file_id = update.message.photo[-1].file_id
        elif update.message.video:
            # Получаем видео
            media_type = "video"
            file_id = update.message.video.file_id
        else:
            await update.message.reply_text(
                "❌ Поддерживаются только фото и видео!"
            )
            return
        
        # Получаем заказы пользователя для формирования сообщения пересылки
        user_orders = get_user_orders(target_user_id)
        
        # Отправляем медиа пользователю
        if media_type == "photo":
            await context.bot.send_photo(
                chat_id=target_user_id,
                photo=file_id,
                caption="📸 Ваше фото успешно сгенерировано!"
            )
        elif media_type == "video":
            await context.bot.send_video(
                chat_id=target_user_id,
                video=file_id,
                caption="🎬 Ваше видео успешно сгенерировано!"
            )
        
        # Пересылаем медиа в указанный чат (если настроен ID чата)
        if FORWARD_CHAT_ID:
            try:
                # Получаем информацию о боте для формирования ссылки
                bot_info = await context.bot.get_me()
                bot_link = f"https://t.me/{bot_info.username}"
                
                # Формируем информацию о пользователе
                user_info = f"ID: {target_user_id}"
                if user_orders:
                    # Берем информацию из первого заказа
                    first_order = user_orders[0]
                    if first_order.get('username'):
                        user_info = f"@{first_order['username']} (ID: {target_user_id})"
                    elif first_order.get('first_name'):
                        user_info = f"{first_order['first_name']} (ID: {target_user_id})"
                
                # Формируем текстовый запрос
                if user_orders:
                    text_requests = [order['message_text'] for order in user_orders]
                    if len(text_requests) == 1:
                        request_text = f'"{text_requests[0]}"'
                    else:
                        request_text = f'"{text_requests[0]}" (и еще {len(text_requests)-1} заказов)'
                else:
                    request_text = "(заказ не найден)"
                
                # Формируем сообщение пересылки со ссылкой на бота
                media_name = "фото" if media_type == "photo" else "видео"
                forward_message = f"🎨 Сгенерировано {media_name} по текстовому запросу {request_text} для {user_info}\n\n🤖 Перейти к боту: {bot_link}"
                
                if media_type == "photo":
                    await context.bot.send_photo(
                        chat_id=FORWARD_CHAT_ID,
                        photo=file_id,
                        caption=forward_message
                    )
                elif media_type == "video":
                    await context.bot.send_video(
                        chat_id=FORWARD_CHAT_ID,
                        video=file_id,
                        caption=forward_message
                    )
                
                logger.info(f"{media_name.capitalize()} переслано в чат {FORWARD_CHAT_ID}")
                
            except Exception as forward_error:
                logger.error(f"Ошибка при пересылке {media_name} в чат {FORWARD_CHAT_ID}: {forward_error}")
                # Не прерываем основной процесс при ошибке пересылки
        
        # Автоматически удаляем все заказы пользователя после успешного ответа
        deleted_orders = delete_orders_by_user_id(target_user_id)
        
        # Подтверждаем администратору
        media_name = "Фото" if media_type == "photo" else "Видео"
        success_message = f"✅ {media_name} успешно отправлено пользователю {target_user_id}!"
        if deleted_orders:
            success_message += f"\n🗑️ Автоматически удалены заказы: {', '.join(['#' + order_id for order_id in deleted_orders])}"
        else:
            success_message += f"\n📝 У пользователя не было активных заказов"
        
        if FORWARD_CHAT_ID:
            success_message += f"\n📤 {media_name} переслано в целевой чат"
        else:
            success_message += f"\n⚠️ ID чата для пересылки не настроен"
            
        await update.message.reply_text(success_message)
        
        # Очищаем состояние
        del context.bot_data[ADMIN_ID]
        
        logger.info(f"{media_name} от администратора отправлено пользователю {target_user_id}")
        
    except Exception as e:
        logger.error(f"Ошибка при отправке медиа: {e}")
        await update.message.reply_text(f"❌ Не удалось отправить медиа: {e}")

# async def main():
#     """Основная функция"""
#     logger.info("Запуск Telegram бота...")
#     
#     # Создаем приложение с персистентностью
#     persistence = PicklePersistence(filepath="bot_persistence")
#     application = Application.builder().token(TELEGRAM_BOT_TOKEN).persistence(persistence).build()
#     
#     # Добавляем обработчики команд
#     application.add_handler(CommandHandler("start", start_command))
#     application.add_handler(CommandHandler("help", help_command))
#     application.add_handler(CommandHandler("list_orders", list_orders_command))
#     
#     # Обработчик callback'ов (нажатий кнопок)
#     application.add_handler(CallbackQueryHandler(handle_model_selection))
#     
#     # Обработчик команд /delete_[order_id] (с регулярным выражением)
#     application.add_handler(MessageHandler(filters.Regex(r'^\/delete_'), delete_order_command))
#     
#     # Обработчик команд /reply_[user_id] (с регулярным выражением)
#     application.add_handler(MessageHandler(filters.Regex(r'^\/reply_'), handle_reply_command))
#     
#     # Обработчик фото от пользователей (не от администратора)
#     application.add_handler(MessageHandler(filters.PHOTO & ~filters.User(ADMIN_ID), handle_user_photo))
#     
#     # Обработчик фото и видео (только для администратора)
#     application.add_handler(MessageHandler((filters.PHOTO | filters.VIDEO) & filters.User(ADMIN_ID), handle_media_reply))
#     
#     # Обработчик обычных текстовых сообщений (заказы)
#     application.add_handler(MessageHandler(
#         filters.TEXT & ~filters.COMMAND, 
#         handle_order
#     ))
#     
#     logger.info("Обработчики настроены, запускаем polling...")
#     
#     try:
#         # Запускаем бота
#         await application.run_polling(stop_signals=None)
#     except Exception as e:
#         logger.error(f"Ошибка при запуске бота: {e}")
#     finally:
#         try:
#             await application.shutdown()
#         except:
#             pass

if __name__ == "__main__":
    try:
        logger.info("🚀 Запуск бота...")
        import nest_asyncio
        nest_asyncio.apply()
        
        # Создаем приложение
        app = Application.builder().token(TELEGRAM_BOT_TOKEN).build()
        
        # Добавляем обработчики
        app.add_handler(CommandHandler("start", start_command))
        app.add_handler(CommandHandler("help", help_command))
        app.add_handler(CommandHandler("list_orders", list_orders_command))
        
        # Обработчик callback'ов (нажатий кнопок)
        app.add_handler(CallbackQueryHandler(handle_model_selection))
        
        # Динамические обработчики
        app.add_handler(MessageHandler(filters.Regex(r'^\/delete_'), delete_order_command))
        app.add_handler(MessageHandler(filters.Regex(r'^\/reply_'), handle_reply_command))
        
        # Обработчик фото от пользователей (не от администратора)
        app.add_handler(MessageHandler(filters.PHOTO & ~filters.User(ADMIN_ID), handle_user_photo))
        
        # Обработчик фото и видео (только для администратора)
        app.add_handler(MessageHandler((filters.PHOTO | filters.VIDEO) & filters.User(ADMIN_ID), handle_media_reply))
        
        # Обработчик обычных текстовых сообщений (заказы)
        app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_order))
        
        logger.info("✅ Обработчики настроены")
        logger.info("🎯 Бот готов к работе!")
        
        # Запускаем бота
        app.run_polling(drop_pending_updates=True)
        
    except KeyboardInterrupt:
        logger.info("👋 Бот остановлен пользователем")
    except Exception as e:
        logger.error(f"💥 Критическая ошибка: {e}")