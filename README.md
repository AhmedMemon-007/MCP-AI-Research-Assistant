# AI Research Assistant (MCP Server + Client)

A local research assistant that finds papers on arXiv, lets you pick the ones you want, downloads them, and answers your questions using only the text of those papers.

It has three parts:

- **MCP server** (`server.py`): the toolbox. It searches arXiv, downloads PDFs, creates embeddings, searches them, and clears data.
- **Web app** (`app.py`): a Streamlit page that calls the server's tools and uses a small LLM to answer.
- **Terminal client** (`client.py`): the same flow as the web app, built as a LangGraph workflow that runs in the terminal.

The embedding model and the LLM are both free Hugging Face models that run inside the app itself, so no API key is needed. The database is PostgreSQL + pgvector, either installed locally or hosted online on [Neon](https://neon.tech). The web app can be deployed for free on Streamlit Community Cloud.

---
URL= https://mcp-ai-research-assistant.streamlit.app/
---

## Features

- Search arXiv by topic (5 papers by default)
- Pick which papers to use
- Download the PDFs and split them into chunks
- Store chunk embeddings in PostgreSQL with pgvector
- Find the chunks closest in meaning to your question
- Answer with a small LLM that runs inside the app, using only the retrieved text
- Improve the answer with your feedback, as many times as you want
- Erase all data with one click (web app) or on exit (terminal)

---

## Tech Stack

| Part | Tool |
|---|---|
| MCP server / client | FastMCP |
| Web interface | Streamlit |
| Terminal workflow | LangGraph |
| Paper search | `arxiv` Python package |
| PDF loading | PyMuPDF (`PyMuPDFLoader`) |
| Text splitting | `RecursiveCharacterTextSplitter` (1000 chars, 200 overlap) |
| Embeddings | `sentence-transformers/all-MiniLM-L6-v2` (384 dimensions, runs locally) |
| Vector database | PostgreSQL + pgvector (local or Neon) |
| LLM | `Qwen/Qwen2.5-0.5B-Instruct` via `HuggingFacePipeline` (runs inside the app) |
| Deployment | Streamlit Community Cloud + Neon |

---

## Project Structure

```
AI Research MCP Server/
├── server.py           # MCP server: defines the 5 tools, creates DB and tables on start
├── app.py              # Streamlit web app: the full question-answer flow in the browser
├── client.py           # LangGraph terminal client: the same flow in the terminal
├── get_paper.py        # Searches arXiv and saves paper info to the "papers" table
├── download.py         # Downloads a paper's PDF into research_papers/
├── add_embeddings.py   # Splits PDFs into chunks and saves chunk embeddings
├── search.py           # Finds the chunks closest to a question
├── create_db.py        # Creates the database and tables, and clears all data
├── requirements.txt
├── FlowChart.pdf       # Flowchart of the app and how the parts connect
├── .env                # Your database URL (not committed)
└── research_papers/    # Downloaded PDFs (created at runtime)
```

---

## Database

Database name: `vectordb` locally, or `neondb` on Neon. Both have the same two tables.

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
| `get_info` | `topic`, `max_paper` (default 5) | Searches arXiv, saves the papers to `papers`, returns id, title, authors, date and a short summary |
| `download_papers` | `paper_id` | Downloads one paper's PDF into `research_papers/` |
| `vectorise_docs` | `folder` | Chunks and embeds every downloaded paper that has no chunks yet |
| `search_docs` | `question`, `paper_ids` | Returns the text chunks most related to the question, only from the given papers |
| `clear_data` | none | Deletes both tables and the `research_papers/` folder |

---

## Requirements

- Python 3.11+ (3.12 recommended)
- Git
- **One** of these databases:
  - **Neon** (online, free): pgvector is already included, so nothing to install
  - **Local PostgreSQL 18** with the pgvector extension

> **Note:** At the time of writing, pgvector did not build against PostgreSQL 19 on Windows. If you use a local database, use PostgreSQL 18.

---

## Setup

### 1. Create a virtual environment and install packages

```powershell
python -m venv myenv
myenv\Scripts\activate
pip install -r requirements.txt
```

### 2. Set up the database

**Option A: Neon (easiest)**

1. Sign up at [neon.tech](https://neon.tech) and create a project (choose a US region if you plan to deploy on Streamlit Cloud).
2. Click **Connect** and copy the connection string.

No other setup is needed. The tables are created automatically.

**Option B: Local PostgreSQL 18 + pgvector (Windows)**


You need Visual Studio 2022 with **"Desktop development with C++"** installed.

Open **"x64 Native Tools Command Prompt for VS 2022"** as administrator (not PowerShell) and run:

```cmd
cd /d %TEMP% && set "PGROOT=C:\Program Files\PostgreSQL\18" && git clone https://github.com/pgvector/pgvector.git && cd pgvector && nmake /F Makefile.win && nmake /F Makefile.win install
```

On Linux/macOS, follow the instructions in the [pgvector repo](https://github.com/pgvector/pgvector).

### 3. The models

Nothing to install. The first time the app runs, it downloads two small models from Hugging Face:

- `sentence-transformers/all-MiniLM-L6-v2` for embeddings
- `Qwen/Qwen2.5-0.5B-Instruct` for answers

The first answer is slow while the model downloads. After that, the model stays loaded.

### 4. Create the `.env` file

For **Neon**, paste your connection string:

```
DATABASE_URL=postgresql://USER:PASSWORD@ep-xxxx.us-east-1.aws.neon.tech/neondb?sslmode=require
```

For **local PostgreSQL**:

```
DATABASE_URL=postgresql://postgres:YOUR_PASSWORD@localhost:5433/vectordb
```

Use the port of your PostgreSQL 18 install. You can find it in `C:\Program Files\PostgreSQL\18\data\postgresql.conf`.

You do **not** need to create tables yourself. When `server.py` starts:
- `create_database()` checks whether it can connect. If it can (for example on Neon), it does nothing. If not, it creates `vectordb` on your local PostgreSQL.
- `create_table()` turns on pgvector and creates the two tables.

---

## Usage

Both options start `server.py` by themselves. You don't need to run it separately.

### Option 1: Web app (Streamlit)

```powershell
streamlit run app.py
```

1. Type a topic and click **Search papers**
2. Tick the papers you want and click **Download and process**
3. Type a question and click **Ask**
4. Type feedback and click **Improve answer**, as many times as you want
5. Click **Clear all data** to delete everything and start again

### Option 2: Terminal client

```powershell
python client.py
```

1. **Topic:** type a research topic, for example `retrieval augmented generation`
2. **Pick papers:** type the numbers, for example `1,3`
3. Wait while the PDFs are downloaded and embedded
4. **Your question:** ask something about those papers
5. Read the answer
6. **Feedback:** type feedback to get an improved answer, or `exit` to quit

When you exit, all papers, chunks, embeddings and PDFs are deleted.

---

## Deployment (Streamlit Community Cloud)

1. Use a **Neon** database (see Setup, Option A).
2. Push the project to GitHub. `.env` stays out because of `.gitignore`.
3. Go to [share.streamlit.io](https://share.streamlit.io), click **Create app**, and pick:
   - **Repository:** your repo
   - **Branch:** `main`
   - **Main file path:** `app.py`
4. Open **Advanced settings**:
   - **Python version:** 3.12
   - **Secrets** (the quotes are required):
     ```
     DATABASE_URL = "postgresql://USER:PASSWORD@ep-xxxx.us-east-1.aws.neon.tech/neondb?sslmode=require"
     ```
5. Click **Deploy**.

**How it works online:**
- `app.py` starts `server.py` with `PythonStdioTransport(..., env=dict(os.environ))`, which passes `DATABASE_URL` from the Secrets to the MCP server.
- `research_papers/` is created on the cloud server's disk, and `clear_data` deletes it there. The disk is temporary and resets when the app restarts.
- All visitors share one database, so **Clear all data** deletes everyone's papers.
- The LLM runs on the server's CPU, so answers can take 20–60 seconds.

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

See [`FlowChart.pdf`](FlowChart.pdf). Page 1 shows the web app flow, and page 2 shows how the parts connect.

---

## Notes

- The embedding model and the LLM both run inside the app, so no API key is needed and it costs nothing.
- The LLM is very small (0.5B), so answers are short and sometimes less accurate. To use a bigger model, change `model_id` in `app.py` and `client.py`.
- Never commit `.env`. It contains your database password and is listed in `.gitignore`.
- The warning about `HF_TOKEN` is only about download speed for the embedding model, and it can be ignored.
- Every tool call starts `server.py`, which first makes sure the database and tables exist. So the tables are created again automatically after `clear_data`.
- `clear_data` deletes everything. It runs when you click **Clear all data** in the web app, or type `exit` in the terminal client.
