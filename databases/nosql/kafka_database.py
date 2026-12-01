"""
kafka_database.py
FoodGo University Project - Part 2: Apache Kafka Event Streaming

Provides Kafka topic initialization, producer publishing for driver GPS and
order status events, and consumer reading helpers.
"""

import datetime
import json
import os
import time

from kafka import KafkaConsumer, KafkaProducer
from kafka.admin import KafkaAdminClient, NewTopic


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

KAFKA_BOOTSTRAP = (
    os.getenv("KAFKA_BROKER")
    or os.getenv("KAFKA_BOOTSTRAP", "localhost:9092")
)


# ---------------------------------------------------------------------------
# Module-level connection handles (lazy singletons)
# ---------------------------------------------------------------------------

_kafka_producer = None


def _get_producer() -> KafkaProducer:
    """Returns the shared KafkaProducer instance, creating it if needed.

    Parameters:
        None

    Returns:
        KafkaProducer: Shared Kafka producer with UTF-8 key and JSON value serializers.
    """
    global _kafka_producer
    if _kafka_producer is None:
        _kafka_producer = KafkaProducer(
            bootstrap_servers=[KAFKA_BOOTSTRAP],
            value_serializer=lambda v: json.dumps(v).encode("utf-8"),
            key_serializer=lambda k: k.encode("utf-8") if k else None
        )
    return _kafka_producer


def init_kafka(data: dict) -> None:
    """Creates partitioned Kafka topics and publishes initial mock events.

    Deletes and recreates driver-locations and order-status-events (3 partitions
    each), then publishes mock GPS and order status records from mock_data.json.

    Parameters:
        data (dict): Dictionary containing mock data loaded from mock_data.json.

    Returns:
        None
    """
    bootstrap = KAFKA_BOOTSTRAP
    topic_names = ["driver-locations", "order-status-events"]

    admin = KafkaAdminClient(bootstrap_servers=[bootstrap])

    existing = admin.list_topics()
    topics_to_delete = [t for t in topic_names if t in existing]
    if topics_to_delete:
        print(f"  Deleting existing topics: {topics_to_delete}")
        admin.delete_topics(topics_to_delete)
        time.sleep(2)

    new_topics = [
        NewTopic(name="driver-locations",    num_partitions=3, replication_factor=1),
        NewTopic(name="order-status-events", num_partitions=3, replication_factor=1),
    ]
    admin.create_topics(new_topics=new_topics)
    admin.close()
    print("  Kafka topics created: driver-locations (3p), order-status-events (3p).")

    time.sleep(1)

    producer = KafkaProducer(
        bootstrap_servers=[bootstrap],
        value_serializer=lambda v: json.dumps(v).encode("utf-8"),
        key_serializer=lambda k: k.encode("utf-8"),
    )

    gps_events = data.get("gps_events", [])
    print(f"  Publishing {len(gps_events)} GPS events to driver-locations from JSON...")
    for event in gps_events:
        producer.send("driver-locations", key=event["DriverID"], value=event)

    status_events = data.get("order_status_events", [])
    print(f"  Publishing {len(status_events)} order status events to order-status-events from JSON...")
    for event in status_events:
        producer.send("order-status-events", key=event["OrderID"], value=event)

    producer.flush()
    producer.close()
    print("  Kafka initialization complete.")


# ---------------------------------------------------------------------------
# Kafka - Publishing events
# ---------------------------------------------------------------------------

def publish_driver_location(
    driver_id: str,
    latitude: float,
    longitude: float,
    order_id: str = None
) -> bool:
    """Publishes a live GPS LocationRecord event to driver-locations keyed by DriverID.

    Parameters:
        driver_id (str): Driver identifier used as the Kafka partition key.
        latitude (float): Current GPS latitude.
        longitude (float): Current GPS longitude.
        order_id (str, optional): Associated active order ID. Defaults to None.

    Returns:
        bool: True if the event was published and flushed, False on error.
    """
    event = {
        "DriverID": driver_id,
        "OrderID": order_id,
        "Latitude": latitude,
        "Longitude": longitude,
        "Timestamp": datetime.datetime.utcnow().isoformat(),
        "EventType": "GPS_UPDATE"
    }
    try:
        producer = _get_producer()
        producer.send("driver-locations", key=driver_id, value=event)
        producer.flush()
        return True
    except Exception as exc:
        print(f"publish_driver_location failed: {exc}")
        return False


def publish_order_status_event(order_id: str, region_id: str, new_status: str) -> bool:
    """Publishes an order status transition event to order-status-events keyed by OrderID.

    Parameters:
        order_id (str): Order identifier used as the Kafka partition key.
        region_id (str): Region identifier of the order, e.g. "FI-LPR".
        new_status (str): New status string, e.g. "ON_THE_WAY".

    Returns:
        bool: True if the event was published and flushed, False on error.
    """
    event = {
        "OrderID": order_id,
        "RegionID": region_id,
        "Status": new_status,
        "Timestamp": datetime.datetime.utcnow().isoformat(),
        "EventType": "ORDER_STATUS"
    }
    try:
        producer = _get_producer()
        producer.send("order-status-events", key=order_id, value=event)
        producer.flush()
        return True
    except Exception as exc:
        print(f"publish_order_status_event failed: {exc}")
        return False


# ---------------------------------------------------------------------------
# Kafka - Consuming events
# ---------------------------------------------------------------------------

def consume_recent_events(topic: str, max_messages: int = 10) -> list:
    """Reads up to max_messages events from the beginning of a Kafka topic.

    Parameters:
        topic (str): Kafka topic name to read from.
        max_messages (int): Maximum number of messages to return. Defaults to 10.

    Returns:
        list: List of deserialized JSON event dictionaries.
    """
    consumer = KafkaConsumer(
        topic,
        bootstrap_servers=[KAFKA_BOOTSTRAP],
        auto_offset_reset="earliest",
        enable_auto_commit=False,
        consumer_timeout_ms=3000,
        value_deserializer=lambda m: json.loads(m.decode("utf-8")),
        group_id=None
    )

    consumer.seek_to_beginning()

    messages = []
    for msg in consumer:
        messages.append(msg.value)
        if len(messages) >= max_messages:
            break

    consumer.close()
    return messages
