from fastapi import APIRouter, HTTPException, Query, status
from backend.schemas.drivers import DriverLocationResponse, DriverLocationUpdate, DriverOrderResponse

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

@router.post(
    "/{driver_id}/location",
    response_model=DriverLocationResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
def update_driver_location(
    driver_id: int,
    payload: DriverLocationUpdate,
):
    """Publishes a live GPS update for a driver to the Kafka driver-locations topic."""
    try:
        return drivers_bl.publish_driver_location(
            driver_id=driver_id,
            payload=payload,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
