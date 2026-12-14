import psycopg
from langchain_postgres import PGVector
from langchain_community.document_loaders import PyMuPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
import glob
from dotenv import load_dotenv
from langchain_huggingface import HuggingFaceEmbeddings
import os
load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
 
embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)


def add_embedding(folder: str = "research_papers"):
    """Chunk and embed the PDF of every paper that has no chunks yet."""
    if not os.path.exists(folder):
        return "No files found at this location"

    with psycopg.connect(DATABASE_URL) as conn:
        rows = conn.execute("""
            SELECT paper_id
            FROM papers
            WHERE paper_id NOT IN (SELECT paper_id FROM paper_chunks)
        """).fetchall()

        for (paper_id,) in rows:
            file = os.path.join(folder, f"{paper_id}.pdf")
            if not os.path.exists(file):
                continue

            docs = PyMuPDFLoader(file).load()        
            chunks = splitter.split_documents(docs)  

            for c in chunks:
                content = c.page_content.replace("\x00", "")
                vector = str(embeddings.embed_query(content))

                conn.execute("""
                    INSERT INTO paper_chunks (paper_id, page, content, embedding)
                    VALUES (%s, %s, %s, %s::vector)
                """, (paper_id, c.metadata.get("page"), content, vector))

    return f"Added chunks for {len(rows)} papers"