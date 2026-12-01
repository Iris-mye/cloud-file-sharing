#!/bin/sh
set -eu

echo "Waiting for MySQL at ${DB_HOST}:${DB_PORT}..."

until python -c '
import os
import pymysql

connection = pymysql.connect(
    host=os.environ["DB_HOST"],
    port=int(os.environ["DB_PORT"]),
    user=os.environ["DB_USER"],
    password=os.environ["DB_PASSWORD"],
    database=os.environ["DB_NAME"],
    connect_timeout=3,
)
connection.close()
'; do
    echo "MySQL is not ready; retrying in 3 seconds."
    sleep 3
done

echo "Applying database migrations..."
python -m alembic upgrade head

exec python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
