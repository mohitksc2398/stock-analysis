
import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv


# Find the project's root directory.
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Load environment variables from the project-level .env file.
load_dotenv(PROJECT_ROOT / ".env")


def get_connection():
    """Create a connection to the PostgreSQL database."""

    password = os.getenv("POSTGRES_PASSWORD")

    if not password:
        raise RuntimeError(
            "POSTGRES_PASSWORD is missing from the project .env file."
        )

    return psycopg.connect(
        host=os.getenv("POSTGRES_HOST", "127.0.0.1"),
        port=int(os.getenv("POSTGRES_PORT", "5432")),
        dbname=os.getenv("POSTGRES_DB", "stock_analysis"),
        user=os.getenv("POSTGRES_USER", "stock_admin"),
        password=password,
    )


def test_connection():
    """Verify that Python can communicate with PostgreSQL."""

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT
                    current_database(),
                    current_user,
                    version();
                """
            )

            return cursor.fetchone()
