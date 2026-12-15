from databases.sql.connection import get_connection
from psycopg2.extras import RealDictCursor

def get_driver_by_id(driver_id: int, use_replica: bool = True) -> dict | None:
    """Returns a driver record if it exists, or None otherwise."""
    query = """
        SELECT driver_id, transport_type, is_available
        FROM drivers
        WHERE driver_id = %s;
    """
    with get_connection(use_replica=use_replica) as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(query, (driver_id,))
            row = cur.fetchone()
            return dict(row) if row else None