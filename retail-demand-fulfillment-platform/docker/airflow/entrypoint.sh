#!/bin/bash
set -e

# Wait for postgres to be ready
echo "Waiting for PostgreSQL..."
while ! python -c "
import psycopg2, os
conn_str = os.environ.get('AIRFLOW__DATABASE__SQL_ALCHEMY_CONN','')
# Extract connection params from SQLAlchemy URI
conn_str = conn_str.replace('postgresql+psycopg2://', '')
user_pass, host_db = conn_str.split('@')
user, password = user_pass.split(':')
host, db = host_db.split('/')
psycopg2.connect(dbname=db, user=user, password=password, host=host)
" 2>/dev/null; do
  echo "  PostgreSQL not ready yet, retrying in 2s..."
  sleep 2
done
echo "PostgreSQL is ready!"

# Ensure data directories exist and are writable
echo "Ensuring data directories are writable..."
mkdir -p /app/data/raw/generated /app/data/processed
chmod -R 777 /app/data 2>/dev/null || true

# Initialize the database (idempotent - safe to run multiple times)
echo "Initializing Airflow database..."
airflow db init

# Create admin user if it doesn't exist (only relevant for webserver, but harmless for scheduler)
echo "Ensuring admin user exists..."
airflow users create \
  --username admin \
  --password admin \
  --firstname Admin \
  --lastname User \
  --role Admin \
  --email admin@example.com || true

echo "Starting Airflow command: $@"
exec airflow "$@"
