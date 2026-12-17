import psycopg2
from backend.schemas.orders import OrderCreateRequest, OrderResponse, OrderStatusUpdate
from databases.nosql import mongo_database, kafka_database, redis_database
from databases.sql import orders_repo


def create_order(payload: OrderCreateRequest) -> dict:
    """Validates menu items in MongoDB and creates order, items, and payment in PostgreSQL."""
    if not payload.items:
        raise ValueError("Order must contain at least one item")

    restaurant = mongo_database.get_restaurant_menu(
        payload.restaurant_id, 
        payload.restaurant_region_id)
    
    if not restaurant:
        raise LookupError(f"Restaurant {payload.restaurant_id} not found in region {payload.restaurant_region_id}")

    menus = restaurant.get("Menus", [])
    validated_items: list[dict] = []

    for item in payload.items:
        menu_item = None
        for m in menus:
            if m["ItemID"] == item.menu_item_id:
                menu_item = m
                break
        if not menu_item:
            raise ValueError(f"Menu item {item.menu_item_id} not found in restaurant {payload.restaurant_id}")
        
        if not menu_item.get("Available", True):
            raise ValueError(f"Menu item {item.menu_item_id} is not available")

        validated_items.append({
            "menu_item_id": item.menu_item_id,
            "amount": item.amount,
            "unit_price": menu_item["Price"],
        })

    try:
        order = orders_repo.create_order_with_items(
            customer_id=payload.customer_id,
            restaurant_id=payload.restaurant_id,
            restaurant_region_id=payload.restaurant_region_id,
            delivery_address=payload.delivery_address,
            items=validated_items,
            payment_method=payload.payment_method,
        )
    except psycopg2.IntegrityError as exc:
        raise LookupError(f"Customer {payload.customer_id} not found") from exc

    kafka_database.publish_order_status_event(
        order_id=str(order["order_id"]),
        region_id=order["restaurant_region_id"],
        new_status=order["status"],
    )

    return order

def update_order_status(
        order_id: int, 
        payload: OrderStatusUpdate,
        region_id: str | None = None
    ) -> dict:
    """Finds region if omitted and updates order status (and optional driver_id) in PostgreSQL."""
    lock_key = f"order:{region_id}:{order_id}"
    locked = redis_database.acquire_distributed_lock(lock_key)
    if not locked:
        raise ValueError(f"Order {order_id} in region {region_id} is currently locked by another operation")

    try:
        current = orders_repo.get_order_by_id(
            order_id=order_id,
            restaurant_region_id=region_id,
            use_replica=False,
        )
        if current is None:
            raise LookupError(f"Order {order_id} not found in region {region_id}")

        if current["status"] in ("DELIVERED", "CANCELLED"):
            raise ValueError(f"Cannot change status of an order that is already {current['status']}")
        
        
        try:
            updated = orders_repo.update_order_status(
                order_id=order_id,
                restaurant_region_id=region_id,
                new_status=payload.status,
                driver_id=payload.driver_id,
            )
        except psycopg2.IntegrityError as exc:
            raise LookupError(f"Driver {payload.driver_id} not found") from exc
        
        updated["items"] = orders_repo.get_order_items(
            order_id=order_id,
            restaurant_region_id=region_id,
            use_replica=False,
        )

        kafka_database.publish_order_status_event(
            order_id=str(order_id),
            region_id=region_id,
            new_status=payload.status,
        )

    finally:
        redis_database.release_distributed_lock(lock_key)
    return updated
    
def get_customer_orders(
    customer_id: int,
    limit: int = 20,
    offset: int = 0,
) -> list[OrderResponse]:
    """Returns order history for a specific customer."""
    if customer_id <= 0:
        raise ValueError("customer_id must be a positive integer.")
    if limit <= 0 or limit > 100:
        raise ValueError("limit must be between 1 and 100.")
    if offset < 0:
        raise ValueError("offset must be non-negative.")

    orders = orders_repo.get_orders_by_customer(
        customer_id=customer_id,
        limit=limit,
        offset=offset,
        use_replica=True,
    )

    return [OrderResponse(**order) for order in orders]
 
def get_order_by_id(
    order_id: int,
    region_id: str,
    use_replica: bool = True,
) -> OrderResponse:
    """Returns a single order and its line items using composite PK (partition pruning)."""
    if order_id <= 0:
        raise ValueError("order_id must be a positive integer.")
    if not region_id or not region_id.strip():
        raise ValueError("region_id is required.")

    clean_region = region_id.strip()

    order = orders_repo.get_order_by_id(
        order_id=order_id,
        restaurant_region_id=clean_region,
        use_replica=use_replica,
    )
    if not order:
        raise LookupError(f"Order {order_id} not found in region {clean_region}.")

    order["items"] = orders_repo.get_order_items(
        order_id=order_id,
        restaurant_region_id=clean_region,
        use_replica=use_replica,
    )

    return OrderResponse(**order)
