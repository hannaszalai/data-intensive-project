from typing import Any
from pydantic import BaseModel, Field


class MenuItemSchema(BaseModel):
    ItemID: str
    Name: str
    Price: float = Field(..., gt=0)
    Description: str
    Category: str
    Available: bool = True


class MenuItemUpdateFields(BaseModel):
    Name: str | None = None
    Price: float | None = Field(default=None, gt=0)
    Description: str | None = None
    Category: str | None = None
    Available: bool | None = None


class MenuItemUpdateRequest(BaseModel):
    expected_version: int = Field(..., ge=0)
    updates: MenuItemUpdateFields


class RestaurantResponse(BaseModel):
    RestaurantID: str
    Name: str
    RegionID: str
    Address: str
    Rating: float = Field(..., ge=0, le=5)
    version: int = Field(..., ge=0)
    Menus: list[MenuItemSchema] = []
    Reviews: list[dict[str, Any]] = []


class RestaurantListResponse(BaseModel):
    region_id: str
    count: int
    restaurants: list[RestaurantResponse]