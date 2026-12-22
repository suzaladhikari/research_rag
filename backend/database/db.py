import os 
from pathlib import Path 
import psycopg2
from dotenv import load_dotenv
load_dotenv()

def get_connection():
    url = os.getenv("DATABASE_URL")
    if url: 
        return psycopg2.connect(url)
    return psycopg2.connect(host = os.getenv("DB_HOST"), dbname = os.getenv("DB_NAME"), user = os.getenv("DB_USER"), password = os.getenv("DB_PASSWORD"), post = 5432)

def init_db(conn):
    folder = Path(__file__).parent
    with conn,conn.cursor() as cur: 
        cur.execute("SELECT pg_advisory_xact_lock(1)")
        for name in ("uploadedfile.sql", "init.sql"):
            cur.execute((folder/name).read_text())
