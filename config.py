import os
from typing import Optional

# Конфигурация Telegram
TELEGRAM_BOT_TOKEN = "8369959475:AAEc7g_jRX-Up9qltF-vvbhG1OLotOWZIls"

# Конфигурация администратора
ADMIN_ID = 7652146415
ADMIN_USERNAME = "@fexixx6"
ADMIN_NAME = "Fexix"

# Конфигурация чата для пересылки фото
# Чат: https://t.me/ferixdi_veo3_chat
FORWARD_CHAT_ID = -1003044578562

# Конфигурация API
API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000")
FILE_UPLOAD_URL = f"{API_BASE_URL}/uploads"

# Конфигурация базы данных
DATABASE_URL = "sqlite:///./app/orders.db"

# Сообщения
MESSAGES = {
    "welcome": "Привет! Отправьте мне описание изображения, которое вы хотите создать, и я передам ваш заказ в работу!",
    "order_created": "Ваш заказ №{} принят в работу. Ожидайте результат!",
    "order_completed": "Ваш заказ №{} готов! Вот ваш результат:",
    "admin_new_order": "🆕 НОВЫЙ ЗАКАЗ №{}\n👤 Клиент: {} (ID: {})\n📝 Запрос: {}\n📅 Время: {}",
    "admin_order_delivered": "✅ Заказ №{} доставлен клиенту {} (ID: {})",
    "error": "Произошла ошибка. Попробуйте позже."
}
