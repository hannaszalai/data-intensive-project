from datetime import datetime
from decimal import Decimal
from typing import Any, Literal
from pydantic import BaseModel
from backend.schemas.orders import OrderStatus


UserRole = Literal["CUSTOMER", "DRIVER", "RESTAURANT", "ADMIN"]


class AdminStatisticsResponse(BaseModel):
    customers: int
    restaurants: int
    drivers: int
    orders: int


class AdminUserResponse(BaseModel):
    user_id: int
    username: str
    email: str
    phone_number: str | None = None
    role: UserRole
    created_at: datetime


class AdminDriverResponse(BaseModel):
    driver_id: int
    username: str
    email: str
    phone_number: str | None = None
    transport_type: str | None = None
    is_available: bool = False
    created_at: datetime


class AdminOrderResponse(BaseModel):
    order_id: int
    customer_id: int
    customer_name: str | None = None
    restaurant_id: str
    restaurant_name: str | None = None
    restaurant_region_id: str
    driver_id: int | None = None
    driver_name: str | None = None
    status: OrderStatus
    total_amount: Decimal
    delivery_address: str
    created_at: datetime


class DatabaseStatus(BaseModel):
    name: str
    type: str
    status: Literal["online", "degraded", "offline"]
    details: str | None = None


class AdminDatabasesResponse(BaseModel):
    databases: list[DatabaseStatus]

KafkaTopic = Literal["driver-locations", "order-status-events"]


class AdminEventsResponse(BaseModel):
    topic: KafkaTopic
    count: int
    events: list[dict[str, Any]]