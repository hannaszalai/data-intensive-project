#!/usr/bin/env bash
set -euo pipefail

# FoodGo PostgreSQL standby initialization and startup
# Input: REPLICATION_PASSWORD environment variable (optional, falls back to default)
# Output: Standby data directory initialized from Primary, then starts PostgreSQL

DATA_DIR="${PGDATA:-/var/lib/postgresql/data}"
REPL_PW="${REPLICATION_PASSWORD:-replicator_password}"

mkdir -p "$DATA_DIR"
chown postgres:postgres "$DATA_DIR"
chmod 700 "$DATA_DIR"

# Bootstrap only when data directory is empty (skip on subsequent restarts)
if [ -z "$(ls -A "$DATA_DIR")" ]; then
    echo "Starting base backup from postgres-primary..."

    export PGPASSWORD="$REPL_PW"
    until pg_isready -h postgres-primary -p 5432 -U "${POSTGRES_USER:-foodgo_user}" >/dev/null 2>&1; do
        echo "Waiting for postgres-primary to be ready..."
        sleep 2
    done

    gosu postgres pg_basebackup \
        -h postgres-primary \
        -p 5432 \
        -U replicator \
        -D "$DATA_DIR" \
        -Fp \
        -Xs \
        -P \
        -R

    unset PGPASSWORD

    # Create a password file for WAL streaming connections
    escaped_password="${REPL_PW//\\/\\\\}"
    escaped_password="${escaped_password//:/\\:}"

    printf 'postgres-primary:5432:replication:replicator:%s\n' \
        "$escaped_password" > "$DATA_DIR/.pgpass"

    chmod 600 "$DATA_DIR/.pgpass"
    chown postgres:postgres "$DATA_DIR/.pgpass"

    cat >> "$DATA_DIR/postgresql.auto.conf" <<'EOF'

primary_conninfo = 'host=postgres-primary port=5432 user=replicator passfile=/var/lib/postgresql/data/.pgpass application_name=postgres-standby'
EOF

    chown postgres:postgres "$DATA_DIR/postgresql.auto.conf"
    echo "Standby initialization completed."
else
    echo "Standby data directory already initialized; starting PostgreSQL standby..."
fi

exec docker-entrypoint.sh postgres
