import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL


ENV_PATH = Path(__file__).resolve().parent / ".env"
load_dotenv(dotenv_path=ENV_PATH)


def get_engine():
    url = URL.create(
        drivername="mysql+pymysql",
        username=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", ""),
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "3306")),
        database=os.getenv("DB_NAME", "SPTours_Database"),
    )
    return create_engine(url, pool_pre_ping=True, future=True)


def test_connection(engine):
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))


def table_exists(engine, table_name):
    db_name = os.getenv("DB_NAME", "SPTours_Database")
    query = text(
        """
        SELECT COUNT(*)
        FROM information_schema.tables
        WHERE table_schema = :db_name
          AND table_name = :table_name
        """
    )
    with engine.connect() as conn:
        count = conn.execute(query, {"db_name": db_name, "table_name": table_name}).scalar()
    return bool(count)
