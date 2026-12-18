from fastapi import APIRouter, HTTPException, status
import bcrypt
from backend.schemas.auth import LoginRequest, LoginResponse, RegisterRequest, UserResponse
from databases.sql import users_repo
import backend.BL.auth as auth_bl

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
        restaurant_id=user["username"] if user["role"] == "RESTAURANT" else None,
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

@router.post(
    "/register",
    response_model=LoginResponse,
    status_code=status.HTTP_201_CREATED,
)
def register(payload: RegisterRequest) -> LoginResponse:
    """Registers a new user in PostgreSQL primary."""
    try:
        return auth_bl.register_user(payload)
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
