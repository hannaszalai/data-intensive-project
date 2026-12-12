from decimal import Decimal
from psycopg2.extras import RealDictCursor
from databases.sql.connection import get_connection


# ---------------------------------------------------------------------------
# READ (Standby Replica by default)
# ---------------------------------------------------------------------------
def get_orders(
    region_id: str | None = None,
    status: str | None = None,
    limit: int = 20,
    offset: int = 0,
    use_replica: bool = True,
) -> list[dict]:
    """Returns a paginated list of orders, optionally filtered by region and/or status."""
    conditions = []
    params = []

    if region_id:
        conditions.append("restaurant_region_id = %s")
        params.append(region_id)
    if status:
        conditions.append("status = %s")
        params.append(status.upper())

    where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
    params.extend([limit, offset])

    query = f"""
        SELECT order_id, customer_id, restaurant_id, restaurant_region_id,
               status, total_amount, delivery_address, created_at
        FROM orders
        {where_clause}
        ORDER BY created_at DESC
        LIMIT %s OFFSET %s;
    """
    with get_connection(use_replica=use_replica) as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(query, tuple(params))
            return [dict(row) for row in cur.fetchall()]


def get_order_by_id(
    order_id: int,
    restaurant_region_id: str,
    use_replica: bool = True,
) -> dict | None:
    """Returns a single order using the composite primary key (enables partition pruning)."""
    query = """
        SELECT order_id, customer_id, restaurant_id, restaurant_region_id,
               status, total_amount, delivery_address, created_at
        FROM orders
        WHERE order_id = %s AND restaurant_region_id = %s;
    """
    with get_connection(use_replica=use_replica) as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(query, (order_id, restaurant_region_id))
            row = cur.fetchone()
            return dict(row) if row else None


def get_orders_by_customer(
    customer_id: int,
    limit: int = 20,
    offset: int = 0,
    use_replica: bool = True,
) -> list[dict]:
    """Returns order history for a specific customer."""
    query = """
        SELECT order_id, customer_id, restaurant_id, restaurant_region_id,
               status, total_amount, delivery_address, created_at
        FROM orders
        WHERE customer_id = %s
        ORDER BY created_at DESC
        LIMIT %s OFFSET %s;
    """
    with get_connection(use_replica=use_replica) as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(query, (customer_id, limit, offset))
            return [dict(row) for row in cur.fetchall()]


# ---------------------------------------------------------------------------
# CREATE / UPDATE / DELETE (Primary Node)
# ---------------------------------------------------------------------------
def create_order(
    customer_id: int,
    restaurant_id: str,
    restaurant_region_id: str,
    total_amount: Decimal | float,
    delivery_address: str,
    status: str = "PENDING",
    conn=None,
) -> dict:
    """
    Inserts a new order into the appropriate regional partition.
    Accepts an optional existing `conn` to run inside a larger transaction.
    """
    query = """
        INSERT INTO orders (
            customer_id, restaurant_id, restaurant_region_id,
            status, total_amount, delivery_address
        )
        VALUES (%s, %s, %s, %s, %s, %s)
        RETURNING order_id, customer_id, restaurant_id, restaurant_region_id,
                  status, total_amount, delivery_address, created_at;
    """
    params = (
        customer_id,
        restaurant_id,
        restaurant_region_id,
        status.upper(),
        total_amount,
        delivery_address,
    )

    if conn is not None:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(query, params)
            return dict(cur.fetchone())

    with get_connection(use_replica=False) as own_conn:
        with own_conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(query, params)
            return dict(cur.fetchone())


def update_order_status(
    order_id: int,
    restaurant_region_id: str,
    new_status: str,
) -> dict | None:
    """Updates the status of an existing order."""
    query = """
        UPDATE orders
        SET status = %s
        WHERE order_id = %s AND restaurant_region_id = %s
        RETURNING order_id, customer_id, restaurant_id, restaurant_region_id,
                  status, total_amount, delivery_address, created_at;
    """
    with get_connection(use_replica=False) as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(query, (new_status.upper(), order_id, restaurant_region_id))
            row = cur.fetchone()
            return dict(row) if row else None


def delete_order(order_id: int, restaurant_region_id: str) -> bool:
    """Deletes an order and its items by composite primary key. Returns True if deleted."""
    with get_connection(use_replica=False) as conn:
        with conn.cursor() as cur:
            cur.execute(
                "DELETE FROM order_items WHERE order_id = %s AND restaurant_region_id = %s;",
                (order_id, restaurant_region_id),
            )
            cur.execute(
                "DELETE FROM payments WHERE order_id = %s AND restaurant_region_id = %s;",
                (order_id, restaurant_region_id),
            )
            cur.execute(
                "DELETE FROM orders WHERE order_id = %s AND restaurant_region_id = %s;",
                (order_id, restaurant_region_id),
            )
            return cur.rowcount > 0

# ---------------------------------------------------------------------------
# ORDER ITEMS (Partitioned by restaurant_region_id)
# ---------------------------------------------------------------------------
def get_order_items(
    order_id: int,
    restaurant_region_id: str,
    use_replica: bool = True,
) -> list[dict]:
    """Returns all line items for a specific order (with partition pruning)."""
    query = """
        SELECT order_id, restaurant_region_id, line_no,
               menu_item_id, amount, unit_price
        FROM order_items
        WHERE order_id = %s AND restaurant_region_id = %s
        ORDER BY line_no;
    """
    with get_connection(use_replica=use_replica) as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(query, (order_id, restaurant_region_id))
            return [dict(row) for row in cur.fetchall()]


def add_order_items(
    order_id: int,
    restaurant_region_id: str,
    items: list[dict],
    conn=None,
) -> list[dict]:
    """
    Inserts one or more items into order_items.
    """
    query = """
        INSERT INTO order_items (
            order_id, restaurant_region_id, line_no,
            menu_item_id, amount, unit_price
        )
        VALUES (%s, %s, %s, %s, %s, %s)
        RETURNING order_id, restaurant_region_id, line_no,
                  menu_item_id, amount, unit_price;
    """

    def _execute(active_conn):
        inserted = []
        with active_conn.cursor(cursor_factory=RealDictCursor) as cur:
            for idx, item in enumerate(items, start=1):
                line_no = item.get("line_no", idx)
                cur.execute(
                    query,
                    (
                        order_id,
                        restaurant_region_id,
                        line_no,
                        item["menu_item_id"],
                        item["amount"],
                        item["unit_price"],
                    ),
                )
                inserted.append(dict(cur.fetchone()))
        return inserted

    if conn is not None:
        return _execute(conn)

    with get_connection(use_replica=False) as own_conn:
        return _execute(own_conn)


def create_order_with_items(
    customer_id: int,
    restaurant_id: str,
    restaurant_region_id: str,
    delivery_address: str,
    items: list[dict],
    status: str = "PENDING",
) -> dict:
    """
    Creates an order and its line items in a single ACID transaction on primary.
    Automatically calculates total_amount from items.
    """
    total_amount = sum(
        Decimal(str(item["unit_price"])) * int(item["amount"]) for item in items
    )

    with get_connection(use_replica=False) as conn:
        order = create_order(
            customer_id=customer_id,
            restaurant_id=restaurant_id,
            restaurant_region_id=restaurant_region_id,
            total_amount=total_amount,
            delivery_address=delivery_address,
            status=status,
            conn=conn,
        )
        order["items"] = add_order_items(
            order_id=order["order_id"],
            restaurant_region_id=restaurant_region_id,
            items=items,
            conn=conn,
        )
        return order