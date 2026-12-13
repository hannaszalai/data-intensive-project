from fastapi import APIRouter, HTTPException, Query, status
from backend.schemas.admin import (
    AdminDatabasesResponse,
    AdminDriverResponse,
    AdminOrderResponse,
    AdminStatisticsResponse,
    AdminUserResponse,
)
from backend.schemas.restaurants import RestaurantResponse
import backend.BL.admin as admin_bl

router = APIRouter(prefix="/admin", tags=["Admin"])


@router.get("/statistics", response_model=AdminStatisticsResponse)
def get_admin_statistics():
    """Returns total counts of customers, restaurants, drivers and orders."""
    try:
        return admin_bl.get_admin_statistics()
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        ) from exc


@router.get("/orders", response_model=list[AdminOrderResponse])
def get_admin_orders(
    limit: int | None = Query(
        default=None,
        ge=1,
        description="Optional limit for recent orders (e.g. 10)",
    ),
    region_id: str | None = Query(
        default=None,
        description="Optional region ID filter (e.g. FI-LPR)",
    ),
):
    """Returns all orders or the most recent N orders when limit is provided."""
    try:
        return admin_bl.get_admin_orders(limit=limit, region_id=region_id)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc


@router.get("/users", response_model=list[AdminUserResponse])
def get_admin_users():
    """Returns all registered users."""
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Not implemented yet",
    )


@router.get("/restaurants", response_model=list[RestaurantResponse])
def get_admin_restaurants():
    """Returns all restaurants across all regions."""
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Not implemented yet",
    )


@router.get("/drivers", response_model=list[AdminDriverResponse])
def get_admin_drivers():
    """Returns all delivery drivers."""
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Not implemented yet",
    )


@router.get("/databases", response_model=AdminDatabasesResponse)
def get_admin_databases():
    """Returns connection and health status of PostgreSQL, MongoDB, Redis and Kafka."""
    return admin_bl.get_admin_databases()