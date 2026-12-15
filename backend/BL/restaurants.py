from backend.schemas.restaurants import MenuItemSchema, MenuItemUpdateRequest
from databases.nosql import mongo_database
from databases.sql import orders_repo


def get_restaurants(
    region_id: str,
)-> dict:
    """Returns all restaurants in the given region."""
    if not region_id:
        raise ValueError("Region ID is required")
    restaurants = mongo_database.get_restaurants_by_region(
        region_id, 
        )
    return {
        "region_id": region_id,
        "restaurants": restaurants,
        "count": len(restaurants),
    }


def get_restaurant_menu(
    restaurant_id: str,
    region_id: str,
    category: str | None = None,
)-> dict:
    """Returns a restaurant document including its menu, optionally filtered by category."""

    if not restaurant_id:
        raise ValueError("Restaurant ID is required")
    if not region_id:
        raise ValueError("Region ID is required")

    restaurant = mongo_database.get_restaurant_menu(
        restaurant_id, 
        region_id
        )
    if not restaurant:
        raise LookupError(f"Restaurant {restaurant_id} not found in region {region_id}")

    if category and category.strip():
        target = category.strip().lower()
        filtered_menus = [
            item
            for item in restaurant.get("Menus", [])
            if item.get("Category", "").lower() == target
        ]
        return {**restaurant, "Menus": filtered_menus}
    return restaurant


def get_restaurant_orders(
    restaurant_id: str,
    region_id: str | None = None,
) -> list[dict]:
    """Returns incoming and active orders for a specific restaurant."""
    
    if not restaurant_id or not restaurant_id.strip():
        raise ValueError("Restaurant ID is required")

    restaurant_id = restaurant_id.strip()
    region_id = region_id.strip()

    orders = orders_repo.get_orders_by_restaurant(
        restaurant_id=restaurant_id,
        region_id=region_id,
        use_replica=True,
    )

    if not orders and region_id:
        restaurant = mongo_database.get_restaurant_menu(
            restaurant_id=restaurant_id,
            region_id=region_id,
        )
        if not restaurant:
            raise LookupError(
                f"Restaurant {restaurant_id} not found in region {region_id}"
            )

    return orders


def add_menu_item(
    restaurant_id: str,
    region_id: str,
    payload: MenuItemSchema,
)-> dict:
    """Appends a new item to the restaurant's menu."""

    if not restaurant_id or not restaurant_id.strip():
        raise ValueError("Restaurant ID is required")
    if not region_id or not region_id.strip():
        raise ValueError("Region ID is required")

    restaurant_id = restaurant_id.strip()
    region_id = region_id.strip()

    restaurant = mongo_database.get_restaurant_menu(
        restaurant_id=restaurant_id,
        region_id=region_id,
    )
    if not restaurant:
        raise LookupError(f"Restaurant {restaurant_id} not found in region {region_id}")

    existing_ids = {item.get("ItemID") for item in restaurant.get("Menus", [])}
    if payload.ItemID in existing_ids:
        raise ValueError(
            f"Menu item {payload.ItemID} already exists in restaurant {restaurant_id}"
        )
    new_item = payload.model_dump()
    created = mongo_database.add_menu_item(
        restaurant_id=restaurant_id,
        region_id=region_id,
        new_item=new_item,
    )
    if not created:
        raise LookupError(
            f"Restaurant {restaurant_id} not found in region {region_id}"
        )

    return new_item


def update_menu_item(
    restaurant_id: str,
    region_id: str,
    item_id: str,
    payload: MenuItemUpdateRequest,
)-> dict:
    """Updates a menu item using Optimistic Concurrency Control."""
    if not restaurant_id or not restaurant_id.strip():
        raise ValueError("Restaurant ID is required")
    if not region_id or not region_id.strip():
        raise ValueError("Region ID is required")
    if not item_id or not item_id.strip():
        raise ValueError("Item ID is required")

    restaurant_id = restaurant_id.strip()
    region_id = region_id.strip()
    item_id = item_id.strip()

    updates = payload.updates.model_dump(exclude_unset=True)
    if not updates:
        raise ValueError("At least one field must be provided for update")

    restaurant = mongo_database.get_restaurant_menu(
        restaurant_id=restaurant_id,
        region_id=region_id,
    )
    if not restaurant:
        raise LookupError(f"Restaurant {restaurant_id} not found in region {region_id}")

    existing_item = next(
        (item for item in restaurant.get("Menus", []) if item.get("ItemID") == item_id),
        None,
    )
    if existing_item is None:
        raise LookupError(f"Menu item {item_id} not found in restaurant {restaurant_id}")

    updated_item = mongo_database.update_menu_item_optimistic(
        restaurant_id=restaurant_id,
        region_id=region_id,
        item_id=item_id,
        expected_version=payload.expected_version,
        updates=updates,
    )
    if not updated_item:
        raise RuntimeError(
            f"Version conflict for restaurant {restaurant_id} "
            f"(expected version {payload.expected_version})"
        )

    return {
        "restaurant_id": restaurant_id,
        "version": payload.expected_version + 1,
        "item": {**existing_item, **updates},
    }

def delete_menu_item(
    restaurant_id: str,
    region_id: str,
    item_id: str,
) -> None:
    """Deletes a product from the restaurant's menu."""
    if not restaurant_id or not restaurant_id.strip():
        raise ValueError("Restaurant ID is required")
    if not region_id or not region_id.strip():
        raise ValueError("Region ID is required")
    if not item_id or not item_id.strip():
        raise ValueError("Item ID is required")

    restaurant_id = restaurant_id.strip()
    region_id = region_id.strip()
    item_id = item_id.strip()

    deleted = mongo_database.delete_menu_item(
        restaurant_id=restaurant_id,
        region_id=region_id,
        item_id=item_id,
    )
    if not deleted:
        raise LookupError(
            f"Menu item {item_id} not found in restaurant {restaurant_id} (region {region_id})"
        )