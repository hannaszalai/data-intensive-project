
from databases.nosql import mongo_database, kafka_database, redis_database
from databases.sql import orders_repo, drivers_repo
from backend.schemas.drivers import DriverOrderResponse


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
    