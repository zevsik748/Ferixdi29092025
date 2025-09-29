#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import logging
import os
import asyncio
from datetime import datetime
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Токен бота (должен быть установлен в переменной окружения)
BOT_TOKEN = os.getenv('BOT_TOKEN', '7708132982:AAGtjYAW7LCz_8JJ0QLEg1F3nOSHAu6O_Kk')

# Хранилище заказов
orders = []

# Доступные модели
MODELS = {
    'nano_banana': 'Nano Banana 🍌',
    'gpt4_turbo': 'GPT-4 Turbo ⚡',
    'claude_sonnet': 'Claude Sonnet 🎵',
    'gemini_pro': 'Gemini Pro 💎',
    'llama_70b': 'Llama 70B 🦙'
}

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Обработчик команды /start"""
    user = update.effective_user
    welcome_text = f"""
Привет, {user.first_name}! 👋

Я бот для работы с различными AI моделями.

Доступные команды:
/start - Главное меню
/generate - Генерация текста
/list_orders - Список ваших заказов
/help - Помощь

Выберите действие:
"""
    
    keyboard = [
        [InlineKeyboardButton("🤖 Генерировать текст", callback_data='generate')],
        [InlineKeyboardButton("📋 Мои заказы", callback_data='list_orders')],
        [InlineKeyboardButton("❓ Помощь", callback_data='help')]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(welcome_text, reply_markup=reply_markup)

async def generate_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Обработчик команды /generate"""
    await show_model_selection(update, context)

async def show_model_selection(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Показать выбор модели"""
    text = "Выберите модель для генерации:"
    
    keyboard = []
    for model_id, model_name in MODELS.items():
        keyboard.append([InlineKeyboardButton(model_name, callback_data=f'model_{model_id}')])
    
    keyboard.append([InlineKeyboardButton("◀️ Назад в меню", callback_data='back_to_menu')])
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    if update.message:
        await update.message.reply_text(text, reply_markup=reply_markup)
    elif update.callback_query:
        await update.callback_query.edit_message_text(text, reply_markup=reply_markup)

async def list_orders_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Обработчик команды /list_orders"""
    await show_orders_list(update, context)

async def show_orders_list(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Показать список заказов"""
    user_id = update.effective_user.id
    user_orders = [order for order in orders if order.get('user_id') == user_id]
    
    if not user_orders:
        text = "У вас пока нет заказов. 📝\n\nНачните с команды /generate для создания первого заказа!"
    else:
        text = f"📋 Ваши заказы ({len(user_orders)}):\n\n"
        for i, order in enumerate(user_orders, 1):
            model_name = MODELS.get(order.get('model', 'unknown'), 'Неизвестная модель')
            created_at = order.get('created_at', 'Неизвестно')
            status = order.get('status', 'pending')
            
            status_emoji = {
                'pending': '⏳',
                'processing': '🔄',
                'completed': '✅',
                'failed': '❌'
            }.get(status, '❓')
            
            text += f"{i}. {model_name}\n"
            text += f"   Статус: {status_emoji} {status}\n"
            text += f"   Создан: {created_at}\n"
            if order.get('prompt'):
                prompt_preview = order['prompt'][:50] + "..." if len(order['prompt']) > 50 else order['prompt']
                text += f"   Запрос: {prompt_preview}\n"
            text += "\n"
    
    keyboard = [[InlineKeyboardButton("◀️ Назад в меню", callback_data='back_to_menu')]]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    if update.message:
        await update.message.reply_text(text, reply_markup=reply_markup)
    elif update.callback_query:
        await update.callback_query.edit_message_text(text, reply_markup=reply_markup)

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Обработчик команды /help"""
    await show_help(update, context)

async def show_help(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Показать помощь"""
    help_text = """
📖 Помощь по использованию бота

🤖 Доступные команды:
/start - Главное меню и приветствие
/generate - Генерация текста с выбором модели
/list_orders - Просмотр всех ваших заказов
/help - Эта справка

🎯 Как использовать:
1. Выберите модель для генерации
2. Введите ваш запрос/промпт
3. Получите результат
4. Проверьте список заказов

💡 Доступные модели:
• Nano Banana 🍌 - Быстрая и легкая модель
• GPT-4 Turbo ⚡ - Мощная модель OpenAI
• Claude Sonnet 🎵 - Модель Anthropic
• Gemini Pro 💎 - Модель Google
• Llama 70B 🦙 - Открытая модель Meta

❓ Нужна помощь? Напишите /help
"""
    
    keyboard = [[InlineKeyboardButton("◀️ Назад в меню", callback_data='back_to_menu')]]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    if update.message:
        await update.message.reply_text(help_text, reply_markup=reply_markup)
    elif update.callback_query:
        await update.callback_query.edit_message_text(help_text, reply_markup=reply_markup)

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Обработчик нажатий на inline кнопки"""
    query = update.callback_query
    
    # ВАЖНО: Подтверждаем получение callback query
    await query.answer()
    
    data = query.data
    
    try:
        if data == 'generate':
            await show_model_selection(update, context)
        
        elif data == 'list_orders':
            await show_orders_list(update, context)
        
        elif data == 'help':
            await show_help(update, context)
        
        elif data == 'back_to_menu':
            await back_to_menu(update, context)
        
        elif data.startswith('model_'):
            model_id = data.replace('model_', '')
            await handle_model_selection(update, context, model_id)
        
        elif data == 'confirm_generate':
            await confirm_generation(update, context)
        
        elif data == 'cancel_generate':
            await show_model_selection(update, context)
            
    except Exception as e:
        logger.error(f"Ошибка в обработчике кнопок: {e}")
        await query.edit_message_text("❌ Произошла ошибка. Попробуйте ещё раз или используйте /start")

async def handle_model_selection(update: Update, context: ContextTypes.DEFAULT_TYPE, model_id: str) -> None:
    """Обработка выбора модели"""
    model_name = MODELS.get(model_id, 'Неизвестная модель')
    
    # Сохраняем выбранную модель в контексте пользователя
    context.user_data['selected_model'] = model_id
    context.user_data['selected_model_name'] = model_name
    
    text = f"✅ Выбрана модель: {model_name}\n\n"
    text += "Теперь отправьте ваш запрос (промпт) для генерации.\n"
    text += "Например: 'Напиши короткую историю про кота' или 'Объясни квантовую физику простыми словами'"
    
    keyboard = [
        [InlineKeyboardButton("🔄 Выбрать другую модель", callback_data='generate')],
        [InlineKeyboardButton("◀️ Назад в меню", callback_data='back_to_menu')]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.callback_query.edit_message_text(text, reply_markup=reply_markup)

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Обработчик текстовых сообщений"""
    user_id = update.effective_user.id
    text = update.message.text
    
    # Если пользователь выбрал модель, обрабатываем как промпт
    if context.user_data.get('selected_model'):
        await process_generation_request(update, context, text)
    else:
        # Если модель не выбрана, предлагаем начать с команды /start
        await update.message.reply_text(
            "Привет! Для начала работы используйте команду /start или выберите действие:",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🚀 Начать", callback_data='back_to_menu')]
            ])
        )

async def process_generation_request(update: Update, context: ContextTypes.DEFAULT_TYPE, prompt: str) -> None:
    """Обработка запроса на генерацию"""
    user_id = update.effective_user.id
    model_id = context.user_data.get('selected_model')
    model_name = context.user_data.get('selected_model_name')
    
    # Создаем новый заказ
    order = {
        'id': len(orders) + 1,
        'user_id': user_id,
        'model': model_id,
        'model_name': model_name,
        'prompt': prompt,
        'status': 'processing',
        'created_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    }
    
    orders.append(order)
    
    # Отправляем подтверждение
    text = f"🔄 Генерирую ответ с помощью {model_name}...\n\n"
    text += f"Ваш запрос: {prompt[:100]}{'...' if len(prompt) > 100 else ''}\n\n"
    text += "⏳ Пожалуйста, подождите..."
    
    processing_message = await update.message.reply_text(text)
    
    # Имитация обработки (в реальности здесь был бы вызов API модели)
    await asyncio.sleep(2)
    
    # Обновляем статус заказа
    order['status'] = 'completed'
    order['result'] = f"✨ Сгенерированный ответ от {model_name}:\n\n"
    order['result'] += f"Это пример ответа на ваш запрос: '{prompt[:50]}...'\n\n"
    order['result'] += "В реальной реализации здесь был бы ответ от выбранной AI модели."
    
    # Показываем результат
    result_text = order['result']
    
    keyboard = [
        [InlineKeyboardButton("🔄 Новая генерация", callback_data='generate')],
        [InlineKeyboardButton("📋 Мои заказы", callback_data='list_orders')],
        [InlineKeyboardButton("◀️ Главное меню", callback_data='back_to_menu')]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    # Редактируем сообщение с результатом
    await processing_message.edit_text(result_text, reply_markup=reply_markup)
    
    # Очищаем выбранную модель из контекста
    context.user_data.pop('selected_model', None)
    context.user_data.pop('selected_model_name', None)

async def back_to_menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Возврат в главное меню"""
    user = update.effective_user
    welcome_text = f"""
Привет, {user.first_name}! 👋

Я бот для работы с различными AI моделями.

Доступные команды:
/start - Главное меню
/generate - Генерация текста
/list_orders - Список ваших заказов
/help - Помощь

Выберите действие:
"""
    
    keyboard = [
        [InlineKeyboardButton("🤖 Генерировать текст", callback_data='generate')],
        [InlineKeyboardButton("📋 Мои заказы", callback_data='list_orders')],
        [InlineKeyboardButton("❓ Помощь", callback_data='help')]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.callback_query.edit_message_text(welcome_text, reply_markup=reply_markup)

async def error_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Обработчик ошибок"""
    logger.error(f"Exception while handling an update: {context.error}")
    
    # Пытаемся отправить сообщение об ошибке пользователю
    try:
        if update.effective_chat:
            await context.bot.send_message(
                chat_id=update.effective_chat.id,
                text="❌ Произошла ошибка. Попробуйте ещё раз или используйте /start"
            )
    except Exception as e:
        logger.error(f"Не удалось отправить сообщение об ошибке: {e}")

def main() -> None:
    """Главная функция для запуска бота"""
    if not BOT_TOKEN:
        logger.error("BOT_TOKEN не установлен!")
        return
    
    # Создаем приложение
    application = Application.builder().token(BOT_TOKEN).build()
    
    # Добавляем обработчики команд
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("generate", generate_command))
    application.add_handler(CommandHandler("list_orders", list_orders_command))
    application.add_handler(CommandHandler("help", help_command))
    
    # Добавляем обработчик callback query (кнопки)
    application.add_handler(CallbackQueryHandler(button_handler))
    
    # Добавляем обработчик текстовых сообщений
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    
    # Добавляем обработчик ошибок
    application.add_error_handler(error_handler)
    
    # Запускаем бота
    logger.info("Запуск бота...")
    application.run_polling(drop_pending_updates=True)

if __name__ == '__main__':
    main()