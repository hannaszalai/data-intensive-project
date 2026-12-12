from fastapi import APIRouter, HTTPException, Query, status
from backend.schemas.drivers import DriverOrderResponse

router = APIRouter(prefix="/drivers", tags=["Driver"])


@router.get("/{driver_id}/orders", response_model=list[DriverOrderResponse])
def get_driver_orders(
    driver_id: int,
    region_id: str | None = Query(
        default=None,
        description="Optional region ID for partition pruning (e.g. FI-LPR)",
    ),
):
    """Returns assigned orders for a driver including customer details, pickup and delivery addresses."""
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Not implemented yet",
    )