from typing import Any
from pydantic import BaseModel


class CartItem(BaseModel):
    ItemID: str 
    Name: str | None 
    Price: float
    Quantity: int


class CartUpdateRequest(BaseModel):
    items: list[CartItem]


class CartResponse(BaseModel):
    CustomerID: str
    Items: list[dict[str, Any]]
    TotalPrice: float = 0.0
    UpdatedAt: str | None = None
