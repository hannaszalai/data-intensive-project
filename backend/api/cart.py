from fastapi import APIRouter, HTTPException, status
from backend.schemas.cart import CartResponse, CartUpdateRequest
from backend.BL import cart as cart_bl

router = APIRouter(prefix="/cart", tags=["Cart (Redis)"])


@router.get("/{customer_id}", response_model=CartResponse)
def get_cart(customer_id: str):
    """Returns the customer's shopping cart stored in Redis (e.g. CUST-201)."""
    try:
        return cart_bl.get_cart(customer_id=customer_id)
    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc


@router.put("/{customer_id}", response_model=CartResponse)
def update_cart(customer_id: str, payload: CartUpdateRequest):
    """Updates a customer's shopping cart in Redis and recalculates TotalPrice."""
    try:
        return cart_bl.update_cart(customer_id=customer_id, payload=payload)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
