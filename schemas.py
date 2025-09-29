from pydantic import BaseModel
from datetime import datetime
from typing import Optional

class OrderBase(BaseModel):
    client_id: str
    client_username: str
    request_text: str

class OrderCreate(OrderBase):
    pass

class OrderUpdate(BaseModel):
    status: Optional[str] = None
    result_file_path: Optional[str] = None
    completed_at: Optional[datetime] = None

class Order(OrderBase):
    id: int
    order_number: int  # Изменено на int для простых номеров
    status: str
    created_at: datetime
    completed_at: Optional[datetime] = None
    result_file_path: Optional[str] = None

    class Config:
        from_attributes = True

class OrderStatus(BaseModel):
    status: str

class OrderStats(BaseModel):
    total: int
    новый: int
    в_работе: int
    выполнен: int
    отменен: int
