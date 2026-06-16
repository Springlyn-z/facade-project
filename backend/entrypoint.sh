#!/bin/bash
set -e

# ── Wait for PostgreSQL ──────────────────────────────────────────────────
echo "Waiting for PostgreSQL to be ready..."
RETRIES=30
until pg_isready -h "$DB_HOST" -p "${DB_PORT:-5432}" -U "$DB_USER" 2>/dev/null || [ $RETRIES -eq 0 ]; do
    sleep 1
    RETRIES=$((RETRIES - 1))
done

if [ $RETRIES -eq 0 ]; then
    echo "PostgreSQL did not become ready in time, exiting."
    exit 1
fi

echo "PostgreSQL is ready."

# ── Start Application ────────────────────────────────────────────────────
echo "Starting Facade Generation API ..."
exec uvicorn main:app --host 0.0.0.0 --port "${PORT:-8000}"
