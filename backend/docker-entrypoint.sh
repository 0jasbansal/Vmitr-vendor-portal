#!/bin/bash
set -e

echo "Waiting for MySQL to be ready..."
while ! python -c "import pymysql, os; pymysql.connect(host=os.getenv('DB_HOST', 'db'), user=os.getenv('DB_USER', 'root'), password=os.getenv('DB_PASS', 'root_password'), database=os.getenv('DB_NAME', 'vendor_portal'), port=int(os.getenv('DB_PORT', 3306)))" 2>/dev/null; do
    sleep 2
done
echo "MySQL is up."

if [ -z "$(ls -A alembic/versions 2>/dev/null)" ]; then
    echo "Creating initial Alembic migration..."
    alembic revision --autogenerate -m "initial_schema"
fi

echo "Running Alembic migrations..."
alembic upgrade head

echo "Seeding default data..."
python seed.py

echo "Starting FastAPI application..."
exec "$@"
