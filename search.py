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
            SELECT title, summary
            FROM papers
            WHERE embedding IS NOT NULL
              AND paper_id = ANY(%s)
            ORDER BY embedding <=> %s::vector
        """, (paper_ids, query_vector)).fetchall()

    return [f"{title}\n{summary}" for title, summary in rows]