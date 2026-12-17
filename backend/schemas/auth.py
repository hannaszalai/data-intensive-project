from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    email: str
    password: str = Field(..., min_length=1)


class RegisterRequest(BaseModel):
    username: str = Field(..., min_length=2, max_length=50)
    email: str
    password: str = Field(..., min_length=6)
    phone_number: str | None = Field(default=None, max_length=20)
    role: Literal["CUSTOMER", "DRIVER"] = "CUSTOMER"


class UserResponse(BaseModel):
    user_id: int
    driver_id: int | None = None
    username: str
    email: str
    phone_number: str | None = None
    role: str
    created_at: datetime


class LoginResponse(BaseModel):
    message: str
    user: UserResponse