import bcrypt
from backend.schemas.auth import LoginResponse, RegisterRequest, UserResponse
from databases.sql import users_repo



def hash_password(plain_password: str) -> str:
    """Hashes a plain-text password using bcrypt."""
    return bcrypt.hashpw(
        plain_password.encode("utf-8"),
        bcrypt.gensalt(),
    ).decode("utf-8")



def register_user(payload: RegisterRequest) -> LoginResponse:
    """Registers a new user in PostgreSQL primary with a bcrypt-hashed password."""
    existing = users_repo.get_user_by_email(
        email=payload.email,
        include_password=False,
        use_replica=False,
    )
    if existing:
        raise RuntimeError("User with this email already exists")

    password_hash = hash_password(payload.password)

    try:
        new_user = users_repo.create_user(
            username=payload.username,
            email=payload.email,
            phone_number=payload.phone_number,
            password_hash=password_hash,
            role=payload.role,
        )
    except Exception as exc:
        raise ValueError(f"Could not create user: {exc}") from exc

    user_data = UserResponse(
        user_id=new_user["user_id"],
        driver_id=new_user["user_id"] if new_user["role"] == "DRIVER" else None,
        restaurant_id=new_user["username"] if new_user["role"] == "RESTAURANT" else None,
        username=new_user["username"],
        email=new_user["email"],
        phone_number=new_user.get("phone_number"),
        role=new_user["role"],
        created_at=new_user["created_at"],
    )

    return LoginResponse(
        message="Registration successful",
        user=user_data,
    )
