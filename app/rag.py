import os
import httpx
from openai import AsyncOpenAI
from agents import function_tool
from app.db import connect
from pgvector import Vector

provider = os.getenv("LLM_PROVIDER", "ollama").lower()
client = AsyncOpenAI() if provider == "openai" else None


async def embed(query: str) -> list[float]:
    if provider == "openai":
        response = await client.embeddings.create(model=os.getenv("EMBEDDING_MODEL", "text-embedding-3-small"), input=query)
        return response.data[0].embedding
    async with httpx.AsyncClient(timeout=120) as http:
        response = await http.post(f"{os.getenv('OLLAMA_BASE_URL', 'http://127.0.0.1:11434')}/api/embed", json={"model": os.getenv("OLLAMA_EMBED_MODEL", "nomic-embed-text"), "input": query})
        response.raise_for_status()
        return response.json()["embeddings"][0]


async def retrieve_policy_context(query: str) -> str:
    vector = await embed(query)
    with connect() as conn:
        rows = conn.execute(
            "SELECT source, content FROM policy_chunks WHERE embedding <=> %s < 0.45 ORDER BY embedding <=> %s LIMIT 4",
            (Vector(vector), Vector(vector)),
        ).fetchall()
    if not rows:
        return ""
    return "\n\n".join(f"SOURCE: {source}\n{content}" for source, content in rows)


@function_tool
async def search_hr_it_policies(query: str) -> str:
    """Search approved HR and IT policy documents. Cite the returned source names."""
    return await retrieve_policy_context(query) or "No policy documents have been indexed."
