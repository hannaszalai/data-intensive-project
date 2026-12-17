from fastapi import APIRouter, HTTPException, Query, status
from backend.schemas.orders import OrderCreateRequest, OrderResponse, OrderStatusUpdate
from backend.BL import orders as orders_bl

router = APIRouter(prefix="/orders", tags=["Orders"])


@router.post(
    "",
    response_model=OrderResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_order(payload: OrderCreateRequest):
    """Creates a new order, its items, and the initial payment record."""
    try:
        return orders_bl.create_order(payload)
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


@router.patch("/{order_id}/status", response_model=OrderResponse)
def update_order_status(
    order_id: int,
    payload: OrderStatusUpdate,
    region_id: str = Query(..., description="Restaurant region ID for partition lookup (e.g. FI-LPR)"),
):
    """Updates the status of an existing order."""
    try:
        return orders_bl.update_order_status(
            order_id=order_id,
            payload=payload,
            region_id=region_id,
        )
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

@router.get("/customer/{customer_id}", response_model=list[OrderResponse])
def get_customer_orders(customer_id: int):
    """Returns order history for a specific customer."""
    try:
        return orders_bl.get_customer_orders(customer_id=customer_id)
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

@router.get("/{order_id}", response_model=OrderResponse)
def get_order_by_id(
    order_id: int,
    region_id: str
):
    """Returns a single order with its items using the composite primary key."""
    try:
        return orders_bl.get_order_by_id(
            order_id=order_id,
            region_id=region_id,
        )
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

