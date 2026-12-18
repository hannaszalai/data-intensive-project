from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    email: str
    password: str = Field(..., min_length=1)


class UserResponse(BaseModel):
    user_id: int
    driver_id: int | None = None
    restaurant_id: str | None = None
    username: str
    email: str
    phone_number: str | None = None
    role: str
    created_at: datetime


class LoginResponse(BaseModel):
    message: str
    user: UserResponse

class RegisterRequest(BaseModel):
    username: str 
    email: str 
    password: str 
    phone_number: str | None 
    role: Literal["CUSTOMER", "DRIVER"] = "CUSTOMER"
    default_address: str | None