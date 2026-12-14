import os
import requests
from dotenv import load_dotenv
load_dotenv()

def downlod(paper_id:str):
    url=f"https://arxiv.org/pdf/{paper_id}"
    response=requests.get(url,timeout=120)

    if "application/pdf" not in response.headers.get("Content-Type", ""):
        return f"{paper_id}: no PDF found"

    os.makedirs("research_papers", exist_ok=True)
    path = f"research_papers/{paper_id.replace('/', '_')}.pdf"

    with open(path,'wb') as f:
        f.write(response.content)
    return f"Saved to {path}"