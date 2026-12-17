from backend.schemas.admin import AdminEventsResponse, KafkaTopic
from databases.nosql import mongo_database, redis_database, kafka_database, serialization
from kafka.admin import KafkaAdminClient
from databases.sql.connection import get_connection
from databases.sql import orders_repo, users_repo, drivers_repo


def get_admin_statistics():
    """Returns total counts of customers, restaurants, drivers and orders.

    Input: None
    Output: dict with counts for customers, restaurants, drivers, and orders.
    """
    sql_counts = orders_repo.get_admin_sql_counts(use_replica=True)
    restaurant_counts = mongo_database.count_restaurants(use_replica=True)
    stats = {
        "customers": sql_counts["customers"],
        "restaurants": restaurant_counts,
        "drivers": sql_counts["drivers"],
        "orders": sql_counts["orders"],
    }
    return stats


def get_admin_orders(limit: int | None = None, region_id: str | None = None):
    """Returns all orders or the most recent N orders when limit is provided.

    Input:
        limit (int | None): Optional max number of orders.
        region_id (str | None): Optional region ID filter.
    Output:
        list[dict]: Order dictionaries enriched with restaurant_name.
    """
    orders = orders_repo.get_admin_orders(
        limit=limit,
        region_id=region_id,
        use_replica=True,
    )

    restaurant_cache: dict[tuple[str, str], dict] = {}
    for order in orders:
        key = (order["restaurant_id"], order["restaurant_region_id"])
        if key not in restaurant_cache:
            restaurant_cache[key] = mongo_database.get_restaurant_menu(
                restaurant_id=order["restaurant_id"],
                region_id=order["restaurant_region_id"],
            )
        order["restaurant_name"] = restaurant_cache[key].get("Name")
    return orders


def get_admin_users() -> list[dict]:
    """Returns all registered users from PostgreSQL.

    Input: None
    Output: list[dict] of user records without passwords.
    """
    return users_repo.get_users(limit=1000, use_replica=True)


def get_admin_restaurants() -> list[dict]:
    """Returns all restaurants across all regions from MongoDB.

    Input: None
    Output: list[dict] of restaurant documents.
    """
    client = mongo_database._get_mongo_client(use_replica=True)
    db = client[mongo_database.DB_NAME]
    cursor = db.restaurants.find({}, {"_id": 0})
    return [serialization._make_serializable(doc) for doc in cursor]


def get_admin_drivers() -> list[dict]:
    """Returns all delivery drivers joined with user profile data.

    Input: None
    Output: list[dict] of driver records.
    """
    return drivers_repo.get_all_drivers(use_replica=True)


def _check_postgres(name: str, use_replica: bool) -> dict:
    try:
        with get_connection(use_replica=use_replica) as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1;")
        return {
            "name": name,
            "type": "PostgreSQL",
            "status": "online",
            "details": "Connected",
        }
    except Exception as exc:
        return {
            "name": name,
            "type": "PostgreSQL",
            "status": "offline",
            "details": str(exc),
        }


def _check_mongo(name: str, use_replica: bool) -> dict:
    try:
        client = mongo_database._get_mongo_client(use_replica=use_replica)
        client.admin.command("ping")
        return {
            "name": name,
            "type": "MongoDB",
            "status": "online",
            "details": "Connected",
        }
    except Exception as exc:
        return {
            "name": name,
            "type": "MongoDB",
            "status": "offline",
            "details": str(exc),
        }


def _check_redis() -> dict:
    try:
        r = redis_database._get_redis()
        r.ping()
        return {
            "name": "Redis Cache",
            "type": "Redis",
            "status": "online",
            "details": "Connected",
        }
    except Exception as exc:
        return {
            "name": "Redis Cache",
            "type": "Redis",
            "status": "offline",
            "details": str(exc),
        }


def _check_kafka() -> dict:
    try:
        admin = KafkaAdminClient(
            bootstrap_servers=[kafka_database.KAFKA_BOOTSTRAP],
            request_timeout_ms=2000,
        )
        topics = sorted(admin.list_topics())
        admin.close()
        return {
            "name": "Apache Kafka",
            "type": "Kafka",
            "status": "online",
            "details": f"Topics: {', '.join(topics)}" if topics else "Connected",
        }
    except Exception as exc:
        return {
            "name": "Apache Kafka",
            "type": "Kafka",
            "status": "offline",
            "details": str(exc),
        }


def get_admin_databases() -> dict:
    """Returns connection and health status of PostgreSQL, MongoDB, Redis and Kafka.

    Input: None
    Output: dict containing list of database health status dictionaries.
    """
    return {
        "databases": [
            _check_postgres("PostgreSQL Primary", use_replica=False),
            _check_postgres("PostgreSQL Standby Replica", use_replica=True),
            _check_mongo("MongoDB Primary", use_replica=False),
            _check_mongo("MongoDB Secondary", use_replica=True),
            _check_redis(),
            _check_kafka(),
        ]
    }


def get_kafka_events(topic: KafkaTopic, limit: int = 10) -> AdminEventsResponse:
    """Reads recent events from the selected Kafka topic."""
    events = kafka_database.consume_recent_events(topic=topic, max_messages=limit)
    return AdminEventsResponse(
        topic=topic,
        count=len(events),
        events=events,
    )
