import os
from db import get_connection

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def read_sql(filename):
    with open(os.path.join(BASE_DIR, filename), encoding="utf-8") as f:
        return f.read()


def init_db():
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(read_sql("schema.sql"))
            cur.execute("SELECT COUNT(*) AS total FROM departments")
            if cur.fetchone()["total"] == 0:
                cur.execute(read_sql("seed.sql"))
        conn.commit()
    finally:
        conn.close()


if __name__ == "__main__":
    init_db()
    print("Database initialised.")
