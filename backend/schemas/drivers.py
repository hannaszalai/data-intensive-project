from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel
from backend.schemas.orders import OrderItemResponse, OrderStatus


class DriverOrderResponse(BaseModel):
    order_id: int
    driver_id: int | None = None
    customer_id: int
    restaurant_id: str
    restaurant_name: str | None = None
    restaurant_region_id: str
    pickup_address: str | None = None
    delivery_address: str
    status: OrderStatus
    total_amount: Decimal
    created_at: datetime
    items: list[OrderItemResponse] = []

class DriverLocationUpdate(BaseModel):
    latitude: float
    longitude: float
    order_id: int | str | None


class DriverLocationResponse(BaseModel):
    message: str
    driver_id: int
    latitude: float
    longitude: float
    order_id: str | None = None