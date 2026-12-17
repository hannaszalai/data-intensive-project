from fastapi import APIRouter, HTTPException, status
from backend.schemas.auth import LoginRequest, LoginResponse, UserResponse
from databases.sql import users_repo

router = APIRouter(tags=["Auth & Users"])


@router.post("/login", response_model=LoginResponse)
def login(payload: LoginRequest) -> LoginResponse:
    """Authenticates a user by email and password against PostgreSQL.

    Input:
        payload (LoginRequest): Object containing 'email' and 'password'.

    Output:
        LoginResponse: Success message and authenticated UserResponse object.
    """
    user = users_repo.get_user_by_email(
        email=payload.email,
        include_password=True,
        use_replica=True,
    )

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    stored_password = user.get("password_hash", "")
    # Allow seeded demo accounts (DEMO_ONLY_NOT_A_PASSWORD_HASH) or exact password match
    is_demo_account = stored_password == "DEMO_ONLY_NOT_A_PASSWORD_HASH"
    if not is_demo_account and stored_password != payload.password:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    user_data = UserResponse(
        user_id=user["user_id"],
        username=user["username"],
        email=user["email"],
        phone_number=user.get("phone_number"),
        role=user["role"],
        created_at=user["created_at"],
    )

    return LoginResponse(
        message="Login successful",
        user=user_data,
    )
