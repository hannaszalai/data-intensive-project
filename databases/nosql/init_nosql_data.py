"""
init_nosql_data.py
FoodGo University Project - Part 2: NoSQL Mock Data Initializer

Loads all mock entities from mock_data.json and initializes MongoDB, Redis,
and Apache Kafka.
"""

import json
import os
from pathlib import Path

from pymongo import MongoClient
import redis

import databases.nosql.kafka_database as kafka_database
import databases.nosql.mongo_database as mongo_database
import databases.nosql.redis_database as redis_database


def load_mock_data(file_path: str = None) -> dict:
    """Loads mock data from a JSON file, defaulting to mock_data.json.

    Parameters:
        file_path (str, optional): Path to the mock data JSON file. Defaults to None.

    Returns:
        dict: Parsed dictionary of all mock data entity groups.
    """
    if file_path is None:
        file_path = Path(__file__).resolve().parent / "mock_data.json"
    else:
        file_path = Path(file_path)

    if not file_path.exists():
        raise FileNotFoundError(f"Mock data file not found at: {file_path}")

    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    return data


def init_nosql_data() -> None:
    """Initializes MongoDB, Redis, and Kafka using data loaded from mock_data.json.

    Parameters:
        None

    Returns:
        None
    """
    print("Initializing FoodGo NoSQL databases using mock_data.json...")

    data = load_mock_data()
    print(f"Loaded mock_data.json successfully ({len(data)} entity groups).")

    print("\n[1/3] MongoDB (primary node direct connection)...")
    mongo_uri = os.getenv("MONGO_PRIMARY_URI", "mongodb://localhost:27017/?directConnection=true")
    mongo_client = MongoClient(mongo_uri)
    mongo_database.clear_and_init_mongodb(mongo_client, data)
    mongo_client.close()

    print("\n[2/3] Redis...")
    redis_host = os.getenv("REDIS_HOST", "localhost")
    redis_port = int(os.getenv("REDIS_PORT", 6379))
    r = redis.Redis(host=redis_host, port=redis_port, decode_responses=True)
    redis_database.init_redis(r, data)

    print("\n[3/3] Kafka...")
    kafka_database.init_kafka(data)

    print("\nDone. All NoSQL mock data initialized successfully from JSON.")


def main() -> None:
    """Entry point wrapper that executes NoSQL data initialization.

    Parameters:
        None

    Returns:
        None
    """
    init_nosql_data()


if __name__ == "__main__":
    main()
