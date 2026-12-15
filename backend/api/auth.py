from fastapi import APIRouter, HTTPException, status
from backend.schemas.auth import LoginRequest, LoginResponse, RegisterRequest, UserResponse

router = APIRouter(tags=["Auth & Users"])


@router.post("/login", response_model=LoginResponse)
def login(payload: LoginRequest):
    """Authenticates a user by email and password."""
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Not implemented yet",
    )