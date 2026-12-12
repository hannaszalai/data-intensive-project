from fastapi import APIRouter, HTTPException, Query, status
from backend.schemas.orders import OrderCreateRequest, OrderResponse, OrderStatusUpdate

router = APIRouter(prefix="/orders", tags=["Orders"])


@router.post(
    "",
    response_model=OrderResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_order(payload: OrderCreateRequest):
    """Creates a new order, its items, and the initial payment record."""
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Not implemented yet",
    )

@router.patch("/{order_id}/status", response_model=OrderResponse)
def update_order_status(
    order_id: int,
    payload: OrderStatusUpdate,
    region_id: str = Query(..., description="Restaurant region ID for partition lookup (e.g. FI-LPR)"),
):
    """Updates the status of an existing order."""
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Not implemented yet",
    )