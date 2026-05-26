"""Database connection helper for the Coordinator API."""

import os
import psycopg2
from contextlib import contextmanager

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "host.docker.internal"),
    "port": os.getenv("DB_PORT", "5432"),
    "dbname": os.getenv("DB_NAME", "timecanvas"),
    "user": os.getenv("DB_USER", "timecanvas"),
    "password": os.getenv("DB_PASSWORD", "localdev"),
}


@contextmanager
def get_db():
    """Get a database connection."""
    conn = psycopg2.connect(**DB_CONFIG)
    conn.autocommit = True
    try:
        yield conn
    finally:
        conn.close()


def execute_query(sql: str, params: tuple = ()) -> list:
    """Execute a query and return results."""
    with get_db() as conn:
        cur = conn.cursor()
        cur.execute(sql, params)
        if cur.description:
            columns = [desc[0] for desc in cur.description]
            return [dict(zip(columns, row)) for row in cur.fetchall()]
        return []


def execute_insert(sql: str, params: tuple = ()) -> None:
    """Execute an insert/update statement."""
    with get_db() as conn:
        cur = conn.cursor()
        cur.execute(sql, params)
        cur.close()
