import os
import arxiv
import psycopg
from dotenv import load_dotenv
load_dotenv()

database=os.getenv("DATABASE_URL")
def get_research(topic:str,max_paper:int):
    client=arxiv.Client()
    search=arxiv.Search(
        query=topic,
        max_results=max_paper,
        sort_by=arxiv.SortCriterion.Relevance
    )

    papers=list(client.results(search))

    papers.sort(
        key= lambda p: (p.published,p.updated), #Sort the papers from left to right
        reverse=True
    )

    with psycopg.connect(database,autocommit=True) as conn:
        results=[]
        for p in papers:
            conn.execute(
                """
                INSERT INTO papers (paper_id, title, authors, summary, published, pdf_url, topic)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (paper_id) DO NOTHING
                """,
                (p.get_short_id(), p.title, [a.name for a in p.authors],
                 p.summary, p.published, p.pdf_url, topic),
            )

            results.append({
                "id": p.get_short_id(),
                "title": p.title,
                "authors": [a.name for a in p.authors][:], 
                "published": p.published.date().isoformat(),
                "summary": p.summary[:50] + "...",            # short preview
            })

    return results
