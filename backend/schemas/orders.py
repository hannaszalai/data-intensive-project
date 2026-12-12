from datetime import datetime
from decimal import Decimal
from typing import Literal
from pydantic import BaseModel, Field


OrderStatus = Literal[
    "NEW",
    "PENDING",
    "ACCEPTED",
    "PREPARING",
    "READY",
    "ON_THE_WAY",
    "DELIVERED",
    "CANCELLED",
]

PaymentMethod = Literal[
    "CARD",
    "CASH",
    "WALLET",
]

PaymentStatus = Literal[
    "PENDING",
    "COMPLETED",
    "FAILED",
    "REFUNDED",
]


class OrderItemCreate(BaseModel):
    menu_item_id: str
    name: str
    unit_price: Decimal = Field(..., gt=0)
    quantity: int = Field(..., ge=1)


class OrderCreateRequest(BaseModel):
    customer_id: int
    restaurant_id: str = Field(..., min_length=1, max_length=64)
    restaurant_region_id: str = Field(..., min_length=1, max_length=20)
    delivery_address: str = Field(..., min_length=3)
    payment_method: PaymentMethod = "CARD"
    items: list[OrderItemCreate] = Field(..., min_length=1)


class OrderStatusUpdate(BaseModel):
    status: OrderStatus


class OrderItemResponse(BaseModel):
    menu_item_id: str
    name: str
    unit_price: Decimal
    quantity: int


class OrderResponse(BaseModel):
    order_id: int
    customer_id: int
    restaurant_id: str
    restaurant_region_id: str
    status: OrderStatus
    total_amount: Decimal = Field(..., ge=0)
    delivery_address: str
    created_at: datetime
    items: list[OrderItemResponse] = []