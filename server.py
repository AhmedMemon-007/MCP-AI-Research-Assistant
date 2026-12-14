
from fastmcp import FastMCP
from create_db import create_table,clear_all,create_database
from add_embeddings import add_embedding
from download import downlod
from get_paper import get_research
from search import search_papers
from dotenv import load_dotenv
load_dotenv()

mcp=FastMCP("AI RESEARCH ASSISTANT")

@mcp.tool
def get_info(topic:str,max_paper:int=10)->list[dict]:
    """Search arXiv for papers on a topic. Returns a list of papers with
    id, title, authors, published date and a short summary."""
    return get_research(topic, max_paper)

@mcp.tool
def download_papers(paper_id:str)->str:
    """Download one arXiv paper's PDF into the research_papers folder.
    paper_id: the "id" field from get_info results (e.g. "2401.12345v1"),
    not the title or the user's list number. Call once per paper.
    Returns the saved file path, or an error message if no PDF was found.
    """
    return downlod(paper_id)

@mcp.tool
def vectorise_docs(folder:str):
    """
    Split downloaded research paper PDFs into chunks and store their embeddings.

    Use this after papers have been fetched and their PDFs downloaded,
    so the papers can be searched by meaning.

    Only processes papers that have no chunks yet; papers already processed
    or without a downloaded PDF are skipped.

    Returns:
        A message saying how many papers were processed.
    """
    return add_embedding(folder)

@mcp.tool
def search_docs(question: str, paper_ids: list[str]) -> list[str]:
    """Find the text most related to the question, only from the given papers.
    paper_ids: the "id" values of the papers the user selected.
    Returns a list of text passages."""
    return search_papers(question, paper_ids)

@mcp.tool
def clear_data() -> str:
    """Delete all saved papers, chunks, embeddings and downloaded PDFs.
    Call only when the user exits."""
    clear_all()
    return "All data erased"


if __name__ == "__main__":
    create_database()   # makes vectordb if it is missing
    create_table()      # makes the tables
    mcp.run()