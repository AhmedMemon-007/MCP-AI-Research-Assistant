# AI Research Assistant (MCP Server + Client)

A local research assistant that finds papers on arXiv, lets you pick the ones you want, downloads them, and answers your questions using only the text of those papers.

It has two parts:

- **MCP server** (`server.py`): the toolbox. It searches arXiv, downloads PDFs, creates embeddings, searches them, and clears data.
- **MCP client** (`client.py`): the brain. It is a LangGraph workflow that talks to you, calls the server's tools, and uses a local LLM to answer.

Everything runs on your own machine: PostgreSQL + pgvector for storage, a local embedding model, and a local LLM through Ollama.

---

## Features

- Search arXiv by topic (10 papers by default)
- Pick which papers to use
- Download the PDFs and split them into chunks
- Store chunk embeddings in PostgreSQL with pgvector
- Find the chunks closest in meaning to your question
- Answer with a local LLM, using only the retrieved text
- Improve the answer with your feedback, as many times as you want
- Erase all data when you exit

---

## Tech Stack

| Part | Tool |
|---|---|
| MCP server / client | FastMCP |
| Workflow | LangGraph |
| Paper search | `arxiv` Python package |
| PDF loading | PyMuPDF (`PyMuPDFLoader`) |
| Text splitting | `RecursiveCharacterTextSplitter` (1000 chars, 200 overlap) |
| Embeddings | `sentence-transformers/all-MiniLM-L6-v2` (384 dimensions, runs locally) |
| Vector database | PostgreSQL + pgvector |
| LLM | `qwen2.5:1.5b` via Ollama (runs locally) |

---

## Project Structure

```
AI Research MCP Server/
├── server.py           # MCP server: defines the 5 tools, creates DB and tables on start
├── client.py           # LangGraph client: the full question-answer workflow
├── get_paper.py        # Searches arXiv and saves paper info to the "papers" table
├── download.py         # Downloads a paper's PDF into research_papers/
├── add_embeddings.py   # Splits PDFs into chunks and saves chunk embeddings
├── search.py           # Finds the chunks closest to a question
├── create_db.py        # Creates the database and tables, and clears all data
├── requirements.txt
├── .env                # Your database URL (not committed)
└── research_papers/    # Downloaded PDFs (created at runtime)
```

---

## Database

Database name: `vectordb`

**`papers`**: one row per paper found on arXiv

| Column | Type |
|---|---|
| paper_id | TEXT (primary key) |
| title | TEXT |
| authors | TEXT[] |
| summary | TEXT |
| published | TIMESTAMPTZ |
| pdf_url | TEXT |
| topic | TEXT |
| embedding | vector(384) |

**`paper_chunks`**: one row per text chunk from a downloaded PDF

| Column | Type |
|---|---|
| id | SERIAL (primary key) |
| paper_id | TEXT (references `papers`, deleted with it) |
| page | INT |
| content | TEXT |
| embedding | vector(384) |

---

## MCP Tools

| Tool | Input | What it does |
|---|---|---|
| `get_info` | `topic`, `max_paper` (default 10) | Searches arXiv, saves the papers to `papers`, returns id, title, authors, date and a short summary |
| `download_papers` | `paper_id` | Downloads one paper's PDF into `research_papers/` |
| `vectorise_docs` | `folder` | Chunks and embeds every downloaded paper that has no chunks yet |
| `search_docs` | `question`, `paper_ids` | Returns the text chunks most related to the question, only from the given papers |
| `clear_data` | none | Deletes both tables and the `research_papers/` folder |

---

## Requirements

- Python 3.11+
- PostgreSQL **18** (or another version where pgvector builds)
- pgvector extension installed in that PostgreSQL
- Ollama
- Git

> **Note:** At the time of writing, pgvector did not build against PostgreSQL 19 on Windows. Use PostgreSQL 18.

---

## Setup

### 1. Create a virtual environment and install packages

```powershell
python -m venv myenv
myenv\Scripts\activate
pip install -r requirements.txt
```

### 2. Install pgvector (Windows)

You need Visual Studio 2022 with **"Desktop development with C++"** installed.

Open **"x64 Native Tools Command Prompt for VS 2022"** as administrator (not PowerShell) and run:

```cmd
cd /d %TEMP% && set "PGROOT=C:\Program Files\PostgreSQL\18" && git clone https://github.com/pgvector/pgvector.git && cd pgvector && nmake /F Makefile.win && nmake /F Makefile.win install
```

On Linux/macOS, follow the instructions in the [pgvector repo](https://github.com/pgvector/pgvector).

### 3. Install Ollama and the model

Install Ollama from [ollama.com](https://ollama.com), then:

```powershell
ollama pull qwen2.5:1.5b
```

### 4. Create the `.env` file

```
DATABASE_URL=postgresql://postgres:YOUR_PASSWORD@localhost:5433/vectordb
```

Use the port of your PostgreSQL 18 install. You can find it in `C:\Program Files\PostgreSQL\18\data\postgresql.conf`.

You do **not** need to create the database yourself. `server.py` creates `vectordb` and the tables when it starts.

---

## Usage

```powershell
python client.py
```

The client starts `server.py` by itself. Then:

1. **Topic:** type a research topic, for example `retrieval augmented generation`
2. **Pick papers:** type the numbers, for example `1,3`
3. Wait while the PDFs are downloaded and embedded
4. **Your question:** ask something about those papers
5. Read the answer
6. **Feedback:** type feedback to get an improved answer, or `exit` to quit

When you exit, all papers, chunks, embeddings and PDFs are deleted.

---

## Testing the Tools (MCP Inspector)

You can test each tool in the browser without the client or the LLM. Node.js is required.

```powershell
npx @modelcontextprotocol/inspector@latest python server.py
```

Click **Connect**, open **Tools**, and run them in this order:

1. `get_info`: topic `retrieval augmented generation`, max_paper `3`
2. `download_papers`: one `id` from the result
3. `vectorise_docs`: folder `research_papers`
4. `search_docs`: question `What is RAG?`, paper_ids `["<id>"]`

Use `python server.py`, not `fastmcp run`. The database and tables are only created when `server.py` runs directly.

---

## Flowchart

See [`flowchart.md`](flowchart.pdf).

---

## Notes

- The embedding model and the LLM both run locally, so no API key is needed.
- The warning about `HF_TOKEN` is only about download speed for the embedding model, and it can be ignored.
- `clear_data` deletes everything. Each run of `client.py` starts with empty tables.
