from sqlalchemy import create_engine, Column, Integer, String, DateTime, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
import os

# Создаем директорию для базы данных если её нет
db_dir = os.path.dirname(os.path.abspath(__file__))
db_path = os.path.join(db_dir, "orders.db")

# SQLite подключение
SQLALCHEMY_DATABASE_URL = f"sqlite:///{db_path}"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

# Модель заказа
class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)
    order_number = Column(Integer, unique=True, index=True)  # Простые номера: 1, 2, 3...
    client_id = Column(String, index=True)
    client_username = Column(String)
    request_text = Column(Text)
    status = Column(String, default="новый")  # новый, в_работе, выполнен, отменен
    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)
    result_file_path = Column(String, nullable=True)

# Создаем таблицы
Base.metadata.create_all(bind=engine)

# Функция для получения сессии БД
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
