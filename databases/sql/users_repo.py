from psycopg2.extras import RealDictCursor
from databases.sql.connection import get_connection

# ---------------------------------------------------------------------------
# READ (Standby Replica by default)
# ---------------------------------------------------------------------------
def get_users(limit: int = 20, use_replica: bool = True) -> list[dict]:
    """Returns a list of users (without password_hash)."""
    query = """
        SELECT user_id, username, email, phone_number, role, created_at
        FROM users
        ORDER BY user_id
        LIMIT %s;
    """
    with get_connection(use_replica=use_replica) as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(query, (limit,))
            return [dict(row) for row in cur.fetchall()]


def get_user_by_id(user_id: int, use_replica: bool = True) -> dict | None:
    """Returns a single user by user_id."""
    query = """
        SELECT user_id, username, email, phone_number, role, created_at
        FROM users
        WHERE user_id = %s;
    """
    with get_connection(use_replica=use_replica) as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(query, (user_id,))
            row = cur.fetchone()
            return dict(row) if row else None

def get_user_by_email(# TODO check if this function is necessary
    email: str,
    include_password: bool = False,
    use_replica: bool = True,
) -> dict | None:
    """Finds a user by email (set include_password=True for authentication)."""
    cols = "user_id, username, email, phone_number, role, created_at"
    if include_password:
        cols += ", password_hash"

    query = f"SELECT {cols} FROM users WHERE email = %s;"
    with get_connection(use_replica=use_replica) as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(query, (email,))
            row = cur.fetchone()
            return dict(row) if row else None

# ---------------------------------------------------------------------------
# CREATE / UPDATE / DELETE (Primary Node)
# ---------------------------------------------------------------------------
def create_user(
    username: str,
    email: str,
    password_hash: str,
    role: str = "CUSTOMER",
    phone_number: str | None = None,
    default_address: str | None = None,
) -> dict:
    """
    Creates a new user on the primary node.
    If role is 'CUSTOMER', also creates the linked row in customers.
    """
    role = role.upper()
    insert_user_sql = """
        INSERT INTO users (username, email, phone_number, password_hash, role)
        VALUES (%s, %s, %s, %s, %s)
        RETURNING user_id, username, email, phone_number, role, created_at;
    """
    insert_customer_sql = """
        INSERT INTO customers (customer_id, default_address)
        VALUES (%s, %s);
    """
    with get_connection(use_replica=False) as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                insert_user_sql,
                (username, email, phone_number, password_hash, role),
            )
            user = dict(cur.fetchone())

            if role == "CUSTOMER":
                cur.execute(insert_customer_sql, (user["user_id"], default_address))
                user["default_address"] = default_address

            return user


def update_user(
    user_id: int,
    username: str | None = None,
    email: str | None = None,
    phone_number: str | None = None,
) -> dict | None:
    """Updates provided fields for a user. Returns updated user or None."""
    fields = []
    values = []

    if username is not None:
        fields.append("username = %s")
        values.append(username)
    if email is not None:
        fields.append("email = %s")
        values.append(email)
    if phone_number is not None:
        fields.append("phone_number = %s")
        values.append(phone_number)

    if not fields:
        return get_user_by_id(user_id, use_replica=False)

    values.append(user_id)
    query = f"""
        UPDATE users
        SET {', '.join(fields)}
        WHERE user_id = %s
        RETURNING user_id, username, email, phone_number, role, created_at;
    """
    with get_connection(use_replica=False) as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(query, tuple(values))
            row = cur.fetchone()
            return dict(row) if row else None


def update_customer_address(customer_id: int, default_address: str) -> dict | None:
    """Updates default delivery address for a customer."""
    query = """
        UPDATE customers
        SET default_address = %s
        WHERE customer_id = %s
        RETURNING customer_id, default_address;
    """
    with get_connection(use_replica=False) as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(query, (default_address, customer_id))
            row = cur.fetchone()
            return dict(row) if row else None


def delete_user(user_id: int) -> bool:
    """Deletes a user (and linked customer row if present). Returns True if deleted."""
    with get_connection(use_replica=False) as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM customers WHERE customer_id = %s;", (user_id,))
            cur.execute("DELETE FROM users WHERE user_id = %s;", (user_id,))
            return cur.rowcount > 0