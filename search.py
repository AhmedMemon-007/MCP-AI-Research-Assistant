import psycopg
from dotenv import load_dotenv
from langchain_huggingface import HuggingFaceEmbeddings
import os
load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

# Embedding model: turns text into 384 numbers
embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")


def search_papers(query: str, paper_ids: list[str]):
    query_vector = str(embeddings.embed_query(query))

    with psycopg.connect(DATABASE_URL) as conn:
        rows = conn.execute("""
            SELECT content
            FROM paper_chunks
            WHERE paper_id = ANY(%s)
            ORDER BY embedding <=> %s::vector
            LIMIT 5
        """, (paper_ids, query_vector)).fetchall()

    return [content for (content,) in rows]