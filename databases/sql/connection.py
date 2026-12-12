import os
from contextlib import contextmanager
import psycopg2
from psycopg2.extras import RealDictCursor

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
DB_NAME = os.getenv("POSTGRES_DB", "foodgo")
DB_USER = os.getenv("POSTGRES_USER", "foodgo_user")
DB_PASSWORD = os.getenv("POSTGRES_PASSWORD", "foodgo_password")

PRIMARY_HOST = os.getenv("POSTGRES_HOST", "localhost")
PRIMARY_PORT = int(os.getenv("POSTGRES_PORT", "5433"))

STANDBY_HOST = os.getenv("POSTGRES_STANDBY_HOST", "localhost")
STANDBY_PORT = int(os.getenv("POSTGRES_STANDBY_PORT", "5434"))


# ---------------------------------------------------------------------------
# Connection Helpers (Primary = Writes, Standby = Reads)
# ---------------------------------------------------------------------------
@contextmanager
def get_connection(use_replica: bool = False):
    """
    Context manager to connect to PostgreSQL.
    use_replica=False -> writes/reads from primary node.
    use_replica=True  -> reads from standby replica (read-scaling).
    """
    host = STANDBY_HOST if use_replica else PRIMARY_HOST
    port = STANDBY_PORT if use_replica else PRIMARY_PORT

    conn = psycopg2.connect(
        host=host,
        port=port,
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
    )
    try:
        yield conn
        if not use_replica:
            conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def check_connection(use_replica: bool = True) -> dict:
    """Checks the connection and returns whether we are on the primary or standby replica."""
    with get_connection(use_replica=use_replica) as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("SELECT pg_is_in_recovery() AS is_replica, current_database() AS db;")
            return dict(cur.fetchone())