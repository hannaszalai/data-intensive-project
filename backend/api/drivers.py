from fastapi import APIRouter, HTTPException, Query, status
from backend.schemas.drivers import DriverOrderResponse

from backend.BL import drivers as drivers_bl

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
    try:
        return drivers_bl.get_driver_orders(
            driver_id=driver_id,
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