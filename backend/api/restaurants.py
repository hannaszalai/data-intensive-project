from fastapi import APIRouter, HTTPException, Query, status
from backend.schemas.orders import OrderResponse
from backend.schemas.restaurants import (
    MenuItemSchema,
    MenuItemUpdateRequest,
    RestaurantListResponse,
    RestaurantResponse,
)

router = APIRouter(prefix="/restaurants", tags=["Restaurants"])



@router.get("/{region_id}", response_model=RestaurantListResponse)
def get_restaurants(
    region_id: str,
    use_replica: bool = True,
):
    """Returns all restaurants in the given region."""
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Not implemented yet",
    )


@router.get("/{restaurant_id}/menu", response_model=RestaurantResponse)
def get_restaurant_menu(
    restaurant_id: str,
    region_id: str = Query(..., description="Region ID (e.g. FI-LPR)"),
    category: str | None = Query(default=None, description="Optional menu category filter"),
):
    """Returns a restaurant document including its menu, optionally filtered by category."""
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Not implemented yet",
    )

@router.get("/{restaurant_id}/orders", response_model=list[OrderResponse])
def get_restaurant_orders(
    restaurant_id: str,
    region_id: str | None = Query(default=None, description="Optional region ID for partition pruning (e.g. FI-LPR)"),
):
    """Returns incoming and active orders for a specific restaurant."""
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Not implemented yet",
    )


@router.post(
    "/{restaurant_id}/menu",
    status_code=status.HTTP_201_CREATED,
)
def add_menu_item(
    restaurant_id: str,
    payload: MenuItemSchema,
    region_id: str = Query(..., description="Region ID (e.g. FI-LPR)"),
):
    """Appends a new item to the restaurant's menu."""
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Not implemented yet",
    )


@router.patch("/{restaurant_id}/menu/{item_id}")
def update_menu_item(
    restaurant_id: str,
    item_id: str,
    payload: MenuItemUpdateRequest,
    region_id: str = Query(..., description="Region ID (e.g. FI-LPR)"),
):
    """Updates a menu item using Optimistic Concurrency Control (expected_version)."""
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Not implemented yet",
    )

@router.delete(
    "/{restaurant_id}/menu/{item_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_menu_item(
    restaurant_id: str,
    item_id: str,
    region_id: str = Query(..., description="Region ID (e.g. FI-LPR)"),
):
    """Deletes a product from the restaurant's menu."""
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Not implemented yet",
    )