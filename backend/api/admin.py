from fastapi import APIRouter, HTTPException, Query, status
from backend.schemas.admin import (
    AdminDatabasesResponse,
    AdminDriverResponse,
    AdminEventsResponse,
    AdminOrderResponse,
    AdminStatisticsResponse,
    AdminUserResponse,
    KafkaTopic,
)
from backend.schemas.restaurants import RestaurantResponse
import backend.BL.admin as admin_bl

router = APIRouter(prefix="/admin", tags=["Admin"])


@router.get("/statistics", response_model=AdminStatisticsResponse)
def get_admin_statistics():
    """Returns total counts of customers, restaurants, drivers and orders.

    Input: None
    Output: AdminStatisticsResponse with counts from PostgreSQL and MongoDB.
    """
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
    """Returns all orders or the most recent N orders when limit is provided.

    Input:
        limit (int | None): Optional max number of orders to return.
        region_id (str | None): Optional region filter.
    Output:
        list[AdminOrderResponse]: List of order records enriched with restaurant names.
    """
    try:
        return admin_bl.get_admin_orders(limit=limit, region_id=region_id)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc


@router.get("/users", response_model=list[AdminUserResponse])
def get_admin_users():
    """Returns all registered users from PostgreSQL.

    Input: None
    Output: list[AdminUserResponse] containing user profiles without passwords.
    """
    try:
        return admin_bl.get_admin_users()
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        ) from exc


@router.get("/restaurants", response_model=list[RestaurantResponse])
def get_admin_restaurants():
    """Returns all restaurants across all regions from MongoDB.

    Input: None
    Output: list[RestaurantResponse] containing all restaurant documents.
    """
    try:
        return admin_bl.get_admin_restaurants()
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        ) from exc


@router.get("/drivers", response_model=list[AdminDriverResponse])
def get_admin_drivers():
    """Returns all delivery drivers from PostgreSQL.

    Input: None
    Output: list[AdminDriverResponse] joining user and driver profile details.
    """
    try:
        return admin_bl.get_admin_drivers()
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        ) from exc


@router.get("/databases", response_model=AdminDatabasesResponse)
def get_admin_databases():
    """Returns connection and health status of PostgreSQL, MongoDB, Redis and Kafka.

    Input: None
    Output: AdminDatabasesResponse listing health checks for all database nodes.
    """
    return admin_bl.get_admin_databases()

@router.get("/events/{topic}", response_model=AdminEventsResponse)
def get_admin_events(
    topic: KafkaTopic,
    limit: int = Query(
        default=10,
        ge=1,
        le=50,
    ),
):
    """Returns recent events from a Kafka topic (driver-locations or order-status-events)."""
    try:
        return admin_bl.get_kafka_events(topic=topic, limit=limit)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        ) from exc
