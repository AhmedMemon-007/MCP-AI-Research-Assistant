import os
import psycopg
from dotenv import load_dotenv
import shutil

load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL")

def create_database():
    # if we can connect, the database already exists (e.g. on Neon)
    try:
        with psycopg.connect(DATABASE_URL):
            return
    except psycopg.OperationalError:
        pass

    # otherwise connect to the default "postgres" database to create "vectordb"
    admin_url = DATABASE_URL.rsplit("/", 1)[0] + "/postgres"

    with psycopg.connect(admin_url, autocommit=True) as conn:
        exists = conn.execute(
            "SELECT 1 FROM pg_database WHERE datname = 'vectordb'"
        ).fetchone()

        if not exists:
            conn.execute("CREATE DATABASE vectordb")

def create_table():
    with psycopg.connect(DATABASE_URL) as conn:
        conn.execute("CREATE EXTENSION IF NOT EXISTS vector")

        conn.execute("""
            CREATE TABLE IF NOT EXISTS papers (
                paper_id   TEXT PRIMARY KEY,
                title      TEXT NOT NULL,
                authors    TEXT[],
                summary    TEXT,
                published  TIMESTAMPTZ,
                pdf_url    TEXT,
                topic      TEXT,
                embedding  vector(384)
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS paper_chunks (
                id         SERIAL PRIMARY KEY,
                paper_id   TEXT REFERENCES papers(paper_id) ON DELETE CASCADE,
                page       INT,
                content    TEXT,
                embedding  vector(384)
            )
        """)

def clear_all():
    with psycopg.connect(DATABASE_URL) as conn:
        conn.execute("DROP TABLE IF EXISTS paper_chunks, papers")

    if os.path.exists("research_papers"):
        shutil.rmtree("research_papers")