import os
import psycopg
from pgvector.psycopg import register_vector
from pgvector import Vector
from dotenv import load_dotenv

load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://helpdesk:helpdesk@localhost:5432/helpdesk")


def connect():
    conn = psycopg.connect(DATABASE_URL)
    register_vector(conn)
    return conn


def init_db():
    with psycopg.connect(DATABASE_URL, autocommit=True) as conn:
        conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
        conn.execute("CREATE TABLE IF NOT EXISTS employees (employee_id TEXT PRIMARY KEY, leave_days NUMERIC NOT NULL, manager TEXT NOT NULL)")
        embedding_dims = 1536 if os.getenv("LLM_PROVIDER", "ollama").lower() == "openai" else 768
        conn.execute(f"CREATE TABLE IF NOT EXISTS policy_chunks (id BIGSERIAL PRIMARY KEY, source TEXT NOT NULL, content TEXT NOT NULL, embedding vector({embedding_dims}) NOT NULL)")
        conn.execute("CREATE TABLE IF NOT EXISTS tickets (ticket_id BIGSERIAL PRIMARY KEY, category TEXT NOT NULL CHECK (category IN ('HR', 'IT')), summary TEXT NOT NULL, employee_id TEXT, created_at TIMESTAMPTZ NOT NULL DEFAULT NOW())")
        conn.execute("INSERT INTO employees VALUES ('E102', 12, 'Jordan Lee'), ('E205', 7, 'Morgan Patel'), ('E311', 18, 'Taylor Kim') ON CONFLICT (employee_id) DO NOTHING")
