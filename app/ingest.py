"""Embed Markdown policy files from data/policies into Postgres pgvector."""
from pathlib import Path
import httpx
import os
from openai import OpenAI
from app.db import DATABASE_URL, init_db
import psycopg
from pgvector.psycopg import register_vector
import os

ROOT = Path(__file__).resolve().parent.parent
provider = os.getenv("LLM_PROVIDER", "ollama").lower()
client = OpenAI() if provider == "openai" else None


def embed_many(pieces: list[str]) -> list[list[float]]:
    if provider == "openai":
        response = client.embeddings.create(model=os.getenv("EMBEDDING_MODEL", "text-embedding-3-small"), input=pieces)
        return [item.embedding for item in response.data]
    response = httpx.post(f"{os.getenv('OLLAMA_BASE_URL', 'http://127.0.0.1:11434')}/api/embed", json={"model": os.getenv("OLLAMA_EMBED_MODEL", "nomic-embed-text"), "input": pieces}, timeout=300)
    response.raise_for_status()
    return response.json()["embeddings"]


def chunks(text: str, size: int = 900):
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    current = ""
    for p in paragraphs:
        if current and len(current) + len(p) > size:
            yield current
            current = p
        else:
            current = f"{current}\n\n{p}".strip()
    if current:
        yield current


def main():
    init_db()
    with psycopg.connect(DATABASE_URL) as conn:
        register_vector(conn)
        for path in (ROOT / "data" / "policies").glob("*.md"):
            pieces = list(chunks(path.read_text(encoding="utf-8")))
            if not pieces:
                continue
            vectors = embed_many(pieces)
            conn.execute("DELETE FROM policy_chunks WHERE source = %s", (path.name,))
            conn.cursor().executemany("INSERT INTO policy_chunks(source, content, embedding) VALUES (%s, %s, %s)", [(path.name, piece, vector) for piece, vector in zip(pieces, vectors)])
            print(f"Indexed {len(pieces)} chunks from {path.name}")


if __name__ == "__main__":
    main()
