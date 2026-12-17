from databases.nosql import redis_database as redis_db
from backend.schemas.cart import CartResponse, CartUpdateRequest


def get_cart(customer_id: str) -> CartResponse:
    """Retrieves a customer's shopping cart from Redis."""
    clean_id = customer_id.strip()
    if not clean_id:
        raise ValueError("customer_id is required.")

    cart = redis_db.get_cart(clean_id)
    if not cart:
        raise LookupError(f"Cart for customer '{clean_id}' not found in Redis.")

    return CartResponse(**cart)


def update_cart(customer_id: str, payload: CartUpdateRequest) -> CartResponse:
    """Creates or replaces a customer's shopping cart in Redis (TTL 3600s)."""
    clean_id = customer_id.strip()
    if not clean_id:
        raise ValueError("customer_id is required.")

    items_dicts = [item.model_dump(exclude_none=True) for item in payload.items]
    updated = redis_db.update_cart(customer_id=clean_id, items=items_dicts)
    return CartResponse(**updated)
