
from databases.nosql import mongo_database, kafka_database, redis_database
from databases.sql import orders_repo, drivers_repo
from backend.schemas.drivers import DriverLocationResponse, DriverLocationUpdate, DriverOrderResponse


def get_driver_orders(
        driver_id: int, 
        region_id: str | None = None) -> list[DriverOrderResponse]:
    """Returns assigned orders for a driver including customer details, pickup and delivery addresses."""
    driver = drivers_repo.get_driver_by_id(driver_id)
    if not driver:
        raise LookupError(f"Driver {driver_id} not found")

    orders = orders_repo.get_orders_by_driver(driver_id, region_id=region_id)

    for order in orders: 
        restaurant = mongo_database.get_restaurant_menu(
            order["restaurant_id"], 
            order["restaurant_region_id"])
        order["restaurant_name"] = restaurant.get("Name")
        order["pickup_address"] = restaurant.get("Address")

    return [DriverOrderResponse(**order) for order in orders]

def publish_driver_location(driver_id: int,payload: DriverLocationUpdate,) -> DriverLocationResponse:
    """Publishes a driver's live GPS coordinates to Kafka."""
    if driver_id <= 0:
        raise ValueError("driver_id must be a positive integer.")

    order_id_str = str(payload.order_id) if payload.order_id is not None else None

    published = kafka_database.publish_driver_location(
        driver_id=str(driver_id),
        latitude=payload.latitude,
        longitude=payload.longitude,
        order_id=order_id_str,
    )
    if not published:
        raise RuntimeError("Failed to publish driver location to Kafka.")

    return DriverLocationResponse(
        message="Driver location published to Kafka",
        driver_id=driver_id,
        latitude=payload.latitude,
        longitude=payload.longitude,
        order_id=order_id_str,
    )
