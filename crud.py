from sqlalchemy.orm import Session
from sqlalchemy import desc, func
from . import database, schemas
from datetime import datetime

def generate_order_number(db: Session):
    """Генерируем следующий порядковый номер заказа"""
    # Получаем максимальный номер заказа
    max_number = db.query(func.max(database.Order.order_number)).scalar()
    return (max_number or 0) + 1

def create_order(db: Session, order: schemas.OrderCreate):
    """Создание нового заказа"""
    order_number = generate_order_number(db)
    db_order = database.Order(
        order_number=order_number,
        client_id=order.client_id,
        client_username=order.client_username,
        request_text=order.request_text,
        status="новый"
    )
    db.add(db_order)
    db.commit()
    db.refresh(db_order)
    return db_order

def get_orders(db: Session, skip: int = 0, limit: int = 100, status: str = None):
    """Получение списка заказов с фильтрацией по статусу"""
    query = db.query(database.Order).order_by(desc(database.Order.created_at))
    if status:
        query = query.filter(database.Order.status == status)
    return query.offset(skip).limit(limit).all()

def get_order_by_id(db: Session, order_id: int):
    """Получение заказа по ID"""
    return db.query(database.Order).filter(database.Order.id == order_id).first()

def get_order_by_number(db: Session, order_number: int):
    """Получение заказа по номеру"""
    return db.query(database.Order).filter(database.Order.order_number == order_number).first()

def update_order(db: Session, order_id: int, order_update: schemas.OrderUpdate):
    """Обновление заказа"""
    db_order = db.query(database.Order).filter(database.Order.id == order_id).first()
    if db_order:
        update_data = order_update.dict(exclude_unset=True)
        for field, value in update_data.items():
            setattr(db_order, field, value)
        db.commit()
        db.refresh(db_order)
    return db_order

def update_order_by_number(db: Session, order_number: int, order_update: schemas.OrderUpdate):
    """Обновление заказа по номеру"""
    db_order = db.query(database.Order).filter(database.Order.order_number == order_number).first()
    if db_order:
        update_data = order_update.dict(exclude_unset=True)
        for field, value in update_data.items():
            setattr(db_order, field, value)
        db.commit()
        db.refresh(db_order)
    return db_order

def get_order_stats(db: Session):
    """Статистика по заказам"""
    total = db.query(database.Order).count()
    new = db.query(database.Order).filter(database.Order.status == "новый").count()
    in_progress = db.query(database.Order).filter(database.Order.status == "в_работе").count()
    ready = db.query(database.Order).filter(database.Order.status == "выполнен").count()
    cancelled = db.query(database.Order).filter(database.Order.status == "отменен").count()
    
    return {
        "total": total,
        "новый": new,
        "в_работе": in_progress,
        "выполнен": ready,
        "отменен": cancelled
    }
