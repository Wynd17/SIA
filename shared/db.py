import os, time
import psycopg
from psycopg.rows import dict_row

def connect():
    url = os.getenv("DATABASE_URL")
    if not url:
        raise RuntimeError("DATABASE_URL is required")
    last = None
    for _ in range(30):
        try:
            return psycopg.connect(url, row_factory=dict_row)
        except Exception as exc:
            last = exc
            time.sleep(1)
    raise last

def init_db(sql):
    with connect() as conn:
        conn.execute(sql)
