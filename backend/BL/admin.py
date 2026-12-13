from databases.nosql import mongo_database, redis_database, kafka_database
from kafka.admin import KafkaAdminClient
from databases.sql.connection import get_connection
from databases.sql import orders_repo

def get_admin_statistics():
    """Returns total counts of customers, restaurants, drivers and orders."""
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
    """Returns all orders or the most recent N orders when limit is provided."""
    orders = orders_repo.get_admin_orders(
        limit=limit, 
        region_id=region_id, 
        use_replica=True
        )

    restaurant_cache: dict[tuple[str, str], dict] = {}
    for order in orders:
        key = (order["restaurant_id"], order["restaurant_region_id"])
        if key not in restaurant_cache:
            restaurant_cache[key] = mongo_database.get_restaurant_menu(
                restaurant_id=order["restaurant_id"],
                region_id=order["restaurant_region_id"]
            )
        order["restaurant_name"] = restaurant_cache[key].get("Name")
    return orders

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
    """Returns connection and health status of PostgreSQL, MongoDB, Redis and Kafka."""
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