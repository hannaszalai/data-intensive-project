from decimal import Decimal
from psycopg2.extras import RealDictCursor
from databases.sql.connection import get_connection


# ---------------------------------------------------------------------------
# READ (Standby Replica by default)
# ---------------------------------------------------------------------------
def get_payments(
    status: str | None = None,
    payment_method: str | None = None,
    limit: int = 20,
    offset: int = 0,
    use_replica: bool = True,
) -> list[dict]:
    """Returns a paginated list of payments, optionally filtered by status and/or method."""
    conditions = []
    params = []

    if status:
        conditions.append("payment_status = %s")
        params.append(status.upper())
    if payment_method:
        conditions.append("payment_method = %s")
        params.append(payment_method.upper())

    where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
    params.extend([limit, offset])

    query = f"""
        SELECT payment_id, order_id, restaurant_region_id, amount,
               payment_method, payment_status, transaction_reference, created_at
        FROM payments
        {where_clause}
        ORDER BY created_at DESC
        LIMIT %s OFFSET %s;
    """
    with get_connection(use_replica=use_replica) as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(query, tuple(params))
            return [dict(row) for row in cur.fetchall()]


def get_payment_by_id(payment_id: int, use_replica: bool = True) -> dict | None:
    """Returns a single payment by payment_id."""
    query = """
        SELECT payment_id, order_id, restaurant_region_id, amount,
               payment_method, payment_status, transaction_reference, created_at
        FROM payments
        WHERE payment_id = %s;
    """
    with get_connection(use_replica=use_replica) as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(query, (payment_id,))
            row = cur.fetchone()
            return dict(row) if row else None


def get_payment_by_order(
    order_id: int,
    restaurant_region_id: str,
    use_replica: bool = True,
) -> dict | None:
    """Returns the payment linked to a specific order (1:1 via uq_payments_order)."""
    query = """
        SELECT payment_id, order_id, restaurant_region_id, amount,
               payment_method, payment_status, transaction_reference, created_at
        FROM payments
        WHERE order_id = %s AND restaurant_region_id = %s;
    """
    with get_connection(use_replica=use_replica) as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(query, (order_id, restaurant_region_id))
            row = cur.fetchone()
            return dict(row) if row else None


# ---------------------------------------------------------------------------
# CREATE / UPDATE / DELETE (Primary Node)
# ---------------------------------------------------------------------------
def create_payment(
    order_id: int,
    restaurant_region_id: str,
    amount: Decimal | float,
    payment_method: str,
    payment_status: str = "PENDING",
    transaction_reference: str | None = None,
    conn=None,
) -> dict:
    """
    Creates a payment record for an order on the primary node.
    Accepts an optional existing `conn` to run inside a larger transaction.
    """
    query = """
        INSERT INTO payments (
            order_id, restaurant_region_id, amount,
            payment_method, payment_status, transaction_reference
        )
        VALUES (%s, %s, %s, %s, %s, %s)
        RETURNING payment_id, order_id, restaurant_region_id, amount,
                  payment_method, payment_status, transaction_reference, created_at;
    """
    params = (
        order_id,
        restaurant_region_id,
        amount,
        payment_method.upper(),
        payment_status.upper(),
        transaction_reference,
    )

    if conn is not None:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(query, params)
            return dict(cur.fetchone())

    with get_connection(use_replica=False) as own_conn:
        with own_conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(query, params)
            return dict(cur.fetchone())


def update_payment_status(
    payment_id: int,
    new_status: str,
    transaction_reference: str | None = None,
) -> dict | None:
    """Updates payment_status (and optionally transaction_reference)."""
    if transaction_reference is not None:
        query = """
            UPDATE payments
            SET payment_status = %s, transaction_reference = %s
            WHERE payment_id = %s
            RETURNING payment_id, order_id, restaurant_region_id, amount,
                      payment_method, payment_status, transaction_reference, created_at;
        """
        params = (new_status.upper(), transaction_reference, payment_id)
    else:
        query = """
            UPDATE payments
            SET payment_status = %s
            WHERE payment_id = %s
            RETURNING payment_id, order_id, restaurant_region_id, amount,
                      payment_method, payment_status, transaction_reference, created_at;
        """
        params = (new_status.upper(), payment_id)

    with get_connection(use_replica=False) as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(query, params)
            row = cur.fetchone()
            return dict(row) if row else None


def delete_payment(payment_id: int) -> bool:
    """Deletes a payment by payment_id. Returns True if deleted."""
    query = "DELETE FROM payments WHERE payment_id = %s;"
    with get_connection(use_replica=False) as conn:
        with conn.cursor() as cur:
            cur.execute(query, (payment_id,))
            return cur.rowcount > 0