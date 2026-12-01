#!/usr/bin/env bash
set -euo pipefail

# FoodGo PostgreSQL primary replication setup
# Runs during primary container initialization via /docker-entrypoint-initdb.d

REPL_PW="${REPLICATION_PASSWORD:-replicator_password}"

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" -v repl_pw="$REPL_PW" <<'EOSQL'
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'replicator') THEN
        CREATE ROLE replicator WITH REPLICATION LOGIN;
    END IF;
END $$;
ALTER ROLE replicator WITH PASSWORD :'repl_pw';
EOSQL

# Allow replication connections from standby containers on the Docker network
if ! grep -q "host replication replicator 0.0.0.0/0" "$PGDATA/pg_hba.conf"; then
    echo "host replication replicator 0.0.0.0/0 scram-sha-256" >> "$PGDATA/pg_hba.conf"
fi

pg_ctl -D "$PGDATA" reload
