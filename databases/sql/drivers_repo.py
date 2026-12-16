from databases.sql.connection import get_connection
from psycopg2.extras import RealDictCursor


def get_driver_by_id(driver_id: int, use_replica: bool = True) -> dict | None:
    """Returns a driver record if it exists, or None otherwise.

    Input:
        driver_id (int): Unique identifier of the driver.
        use_replica (bool): Read from standby replica if True.
    Output:
        dict | None: Driver record dictionary or None if not found.
    """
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


def get_all_drivers(use_replica: bool = True) -> list[dict]:
    """Returns all delivery drivers joined with their user profile information.

    Input:
        use_replica (bool): Read from standby replica if True.
    Output:
        list[dict]: List of driver dictionaries matching AdminDriverResponse.
    """
    query = """
        SELECT
            d.driver_id,
            u.username,
            u.email,
            u.phone_number,
            d.transport_type,
            d.is_available,
            u.created_at
        FROM drivers d
        JOIN users u ON u.user_id = d.driver_id
        ORDER BY d.driver_id;
    """
    with get_connection(use_replica=use_replica) as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(query)
            return [dict(row) for row in cur.fetchall()]
