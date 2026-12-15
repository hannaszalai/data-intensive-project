"""
mongo_database.py
FoodGo University Project - Part 2: MongoDB Data Access and Initialization

Provides MongoDB replica-set read/write functions with Redis cache-aside,
secondary read scaling, and Optimistic Concurrency Control (OCC).
"""

import json
import os

from pymongo import MongoClient

import databases.nosql.redis_database as redis_db
import databases.nosql.serialization as serialization


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

MONGO_PRIMARY_URI = os.getenv(
    "MONGO_PRIMARY_URI",
    "mongodb://localhost:27017/?directConnection=true"
)
MONGO_SECONDARY_URI = os.getenv(
    "MONGO_SECONDARY_URI",
    "mongodb://localhost:27018/?directConnection=true&readPreference=secondaryPreferred"
)
DB_NAME = os.getenv("MONGO_DB_NAME", "foodgo_nosql")
CACHE_TTL = int(os.getenv("CACHE_TTL", 300))


# ---------------------------------------------------------------------------
# Module-level connection handles (lazy singletons)
# ---------------------------------------------------------------------------

_mongo_primary = None
_mongo_secondary = None


def clear_and_init_mongodb(client: MongoClient, data: dict) -> None:
    """Drops and re-creates foodgo_nosql, inserts mock data, and creates indexes.

    Parameters:
        client (MongoClient): Active MongoDB client connected to the primary node.
        data (dict): Dictionary containing mock data loaded from mock_data.json.

    Returns:
        None
    """
    print("  Dropping existing foodgo_nosql database...")
    client.drop_database(DB_NAME)
    db = client[DB_NAME]

    # --- Restaurants collection ---
    restaurants = data.get("restaurants", [])
    restaurants_col = db["restaurants"]
    print(f"  Inserting {len(restaurants)} restaurant documents from JSON...")
    restaurants_col.insert_many([dict(r) for r in restaurants])

    restaurants_col.create_index("RegionID")
    restaurants_col.create_index("RestaurantID", unique=True)
    print("  Indexes created: RegionID, RestaurantID (unique).")

    total_items = sum(len(r.get("Menus", [])) for r in restaurants)
    total_reviews = sum(len(r.get("Reviews", [])) for r in restaurants)
    print(f"  Total menu items: {total_items}, Total reviews: {total_reviews}")

    # --- Driver locations history collection ---
    locations = data.get("driver_locations_history", [])
    locations_col = db["driver_locations_history"]
    print(f"  Inserting {len(locations)} driver location documents from JSON...")
    locations_col.insert_many([dict(loc) for loc in locations])

    print("  MongoDB initialization complete.")


def _get_mongo_client(use_replica: bool = False) -> MongoClient:
    """Returns the shared MongoClient instance for primary or secondary access.

    Parameters:
        use_replica (bool): If True, returns the secondary replica connection.
            If False, returns the primary node connection. Defaults to False.

    Returns:
        MongoClient: Shared pymongo MongoClient instance.
    """
    global _mongo_primary, _mongo_secondary
    if use_replica:
        if _mongo_secondary is None:
            _mongo_secondary = MongoClient(MONGO_SECONDARY_URI)
        return _mongo_secondary
    if _mongo_primary is None:
        _mongo_primary = MongoClient(MONGO_PRIMARY_URI)
    return _mongo_primary


# ---------------------------------------------------------------------------
# MongoDB - Restaurant and Menu functions
# ---------------------------------------------------------------------------

def get_restaurants_by_region(region_id: str, use_replica: bool = True) -> list:
    """Returns a list of restaurants belonging to the given region.

    Checks Redis cache first (cache:region:{region_id}). On a cache miss,
    queries MongoDB (using the secondary replica by default for read scaling)
    and caches the result in Redis for CACHE_TTL seconds.

    Parameters:
        region_id (str): Region identifier, e.g. "FI-LPR".
        use_replica (bool): If True, read from MongoDB secondary. Defaults to True.

    Returns:
        list: List of restaurant dictionaries in the requested region.
    """
    r = redis_db._get_redis()
    cache_key = f"cache:region:{region_id}"

    cached = r.get(cache_key)
    if cached:
        return json.loads(cached)

    client = _get_mongo_client(use_replica=use_replica)
    db = client[DB_NAME]

    cursor = db.restaurants.find({"RegionID": region_id}, {"_id": 0})
    results = [serialization._make_serializable(doc) for doc in cursor]

    r.setex(cache_key, CACHE_TTL, json.dumps(results))
    return results


def get_restaurant_menu(restaurant_id: str, region_id: str) -> dict:
    """Returns the full restaurant document including its Menus array.

    Checks Redis cache first (cache:menu:{region_id}:{restaurant_id}). On a
    cache miss, queries the MongoDB primary and caches the result in Redis.

    Parameters:
        restaurant_id (str): Restaurant identifier, e.g. "REST-101".
        region_id (str): Region identifier, e.g. "FI-LPR".

    Returns:
        dict: Restaurant document dict, or an empty dict if not found.
    """
    r = redis_db._get_redis()
    cache_key = f"cache:menu:{region_id}:{restaurant_id}"

    cached = r.get(cache_key)
    if cached:
        return json.loads(cached)

    client = _get_mongo_client()
    db = client[DB_NAME]
    doc = db.restaurants.find_one(
        {"RestaurantID": restaurant_id, "RegionID": region_id},
        {"_id": 0}
    )
    if doc is None:
        return {}

    result = serialization._make_serializable(doc)
    r.setex(cache_key, CACHE_TTL, json.dumps(result))
    return result


def update_menu_item_optimistic(
    restaurant_id: str,
    region_id: str,
    item_id: str,
    updates: dict,
    expected_version: int
) -> bool:
    """Updates a menu item on MongoDB primary using Optimistic Concurrency Control.

    Matches both the restaurant and its expected_version. If matched, applies
    the updates to the target menu item, increments version by 1, and
    invalidates the corresponding Redis cache keys.

    Parameters:
        restaurant_id (str): Restaurant identifier.
        region_id (str): Region identifier.
        item_id (str): ItemID of the menu item to update.
        updates (dict): Field-value pairs to update, e.g. {"Price": 9.50}.
        expected_version (int): Version number expected by the caller.

    Returns:
        bool: True if the update succeeded, False on version conflict or miss.
    """
    client = _get_mongo_client()
    db = client[DB_NAME]

    result = db.restaurants.update_one(
        {
            "RestaurantID": restaurant_id,
            "RegionID": region_id,
            "version": expected_version
        },
        {
            "$set": {f"Menus.$[elem].{k}": v for k, v in updates.items()},
            "$inc": {"version": 1}
        },
        array_filters=[{"elem.ItemID": item_id}]
    )

    if result.matched_count == 0:
        return False

    r = redis_db._get_redis()
    r.delete(f"cache:menu:{region_id}:{restaurant_id}")
    r.delete(f"cache:region:{region_id}")
    return True


def add_menu_item(restaurant_id: str, region_id: str, new_item: dict) -> bool:
    """Appends a new menu item to a restaurant's Menus array on MongoDB primary.

    Increments the restaurant's version field by 1 and invalidates the
    corresponding Redis cache keys on success.

    Parameters:
        restaurant_id (str): Restaurant identifier.
        region_id (str): Region identifier.
        new_item (dict): New menu item dictionary to append.

    Returns:
        bool: True if the restaurant was matched and updated, False otherwise.
    """
    client = _get_mongo_client()
    db = client[DB_NAME]

    result = db.restaurants.update_one(
        {"RestaurantID": restaurant_id, "RegionID": region_id},
        {
            "$push": {"Menus": new_item},
            "$inc": {"version": 1}
        }
    )

    if result.matched_count == 0:
        return False

    r = redis_db._get_redis()
    r.delete(f"cache:menu:{region_id}:{restaurant_id}")
    r.delete(f"cache:region:{region_id}")
    return True

def count_restaurants(use_replica: bool = True) -> int:
    """Returns the total number of restaurant documents in MongoDB."""
    client = _get_mongo_client(use_replica=use_replica)
    return client[DB_NAME].restaurants.count_documents({})

def delete_menu_item(restaurant_id: str, region_id: str, item_id: str) -> bool:
    """Removes a menu item from a restaurant's Menus array on MongoDB primary.

    Increments the restaurant's version field by 1 and invalidates the
    corresponding Redis cache keys on success.

    Parameters:
        restaurant_id (str): Restaurant identifier.
        region_id (str): Region identifier.
        item_id (str): ItemID of the menu item to remove.

    Returns:
        bool: True if the menu item was found and removed, False otherwise.
    """
    client = _get_mongo_client()
    db = client[DB_NAME]

    result = db.restaurants.update_one(
        {
            "RestaurantID": restaurant_id,
            "RegionID": region_id,
            "Menus.ItemID": item_id,
        },
        {
            "$pull": {"Menus": {"ItemID": item_id}},
            "$inc": {"version": 1},
        },
    )

    if result.modified_count == 0:
        return False

    r = redis_db._get_redis()
    r.delete(f"cache:menu:{region_id}:{restaurant_id}")
    r.delete(f"cache:region:{region_id}")
    return True
