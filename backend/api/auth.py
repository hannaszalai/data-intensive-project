from fastapi import APIRouter, HTTPException, status
import bcrypt
from backend.schemas.auth import LoginRequest, LoginResponse, UserResponse
from databases.sql import users_repo

router = APIRouter(tags=["Auth & Users"])

def verify_password(plain_password: str, password_hash: str) -> bool:
    """checks if the provided plain password matches the hashed password."""
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"),
            password_hash.encode("utf-8"),
        )
    except ValueError:
        return False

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
    print("DEBUG LOGIN:", bool(user), repr(user.get("password_hash") if user else None), flush=True)


    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    stored_password = user.get("password_hash", "")
    if not verify_password(payload.password, stored_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    user_data = UserResponse(
        user_id=user["user_id"],
        driver_id=user["user_id"] if user["role"] == "DRIVER" else None,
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
