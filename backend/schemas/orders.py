from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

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
    menu_item_id: str = Field(..., min_length=1, max_length=64)
    amount: int = Field(..., ge=1)
    unit_price: Decimal = Field(..., gt=0, max_digits=10, decimal_places=2)


class OrderCreateRequest(BaseModel):
    customer_id: int = Field(..., gt=0)
    restaurant_id: str = Field(..., min_length=1, max_length=64)
    restaurant_region_id: str = Field(..., min_length=1, max_length=20)
    delivery_address: str = Field(..., min_length=3)
    payment_method: PaymentMethod = "CARD"
    items: list[OrderItemCreate] = Field(..., min_length=1)


class OrderStatusUpdate(BaseModel):
    status: OrderStatus
    driver_id: int | None = Field(default=None, gt=0)


class OrderItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    order_id: int
    restaurant_region_id: str
    line_no: int
    menu_item_id: str
    amount: int
    unit_price: Decimal


class OrderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    order_id: int
    customer_id: int
    driver_id: int | None = None
    restaurant_id: str
    restaurant_region_id: str
    status: OrderStatus = "PENDING"
    total_amount: Decimal = Field(..., ge=0, max_digits=12, decimal_places=2)
    delivery_address: str
    created_at: datetime
    items: list[OrderItemResponse] = Field(default_factory=list)