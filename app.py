import sys
import asyncio
from pathlib import Path
import streamlit as st
from fastmcp import Client
from dotenv import load_dotenv
from langchain_ollama import ChatOllama

load_dotenv()

# On Windows, this event loop is needed to start server.py from Streamlit
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

model = ChatOllama(model="qwen2.5:1.5b", temperature=0.3)


def call_tool(name, args):
    """Start server.py, call one tool and return its result."""
    async def run():
        async with Client(Path("server.py")) as client:
            result = await client.call_tool(name, args)
            return result.data
    return asyncio.run(run())


def get_answer(question, chunks, previous_answer, feedback):
    context = "\n\n".join(chunks)
    prompt = f"""Answer the question using only the context below.

Context:
{context}

Question: {question}

Your previous answer:
{previous_answer}

User feedback on previous answers (follow it):
{chr(10).join(feedback)}"""
    return model.invoke(prompt).content


# Values kept between clicks
s = st.session_state
defaults = {"papers": [], "selected_ids": [], "ready": False,
            "question": "", "chunks": [], "answer": "", "feedback": []}
for key, value in defaults.items():
    if key not in s:
        s[key] = value

st.title("AI Research Assistant")

# 1. Search arXiv
topic = st.text_input("Topic")
if st.button("Search papers") and topic:
    with st.spinner("Searching arXiv..."):
        s.papers = call_tool("get_info", {"topic": topic})
    s.ready = False
    s.answer = ""

# 2. Pick papers, download and embed them
if s.papers:
    st.subheader("Pick papers")
    chosen = []
    for p in s.papers:
        if st.checkbox(f"{p['title']} ({p['published']})", key=p["id"]):
            chosen.append(p["id"])

    if st.button("Download and process") and chosen:
        with st.spinner("Downloading and embedding papers..."):
            for paper_id in chosen:
                call_tool("download_papers", {"paper_id": paper_id})
            call_tool("vectorise_docs", {"folder": "research_papers"})
        s.selected_ids = chosen
        s.ready = True

# 3. Ask a question
if s.ready:
    st.subheader("Ask a question")
    question = st.text_input("Your question")
    if st.button("Ask") and question:
        with st.spinner("Finding answer..."):
            s.chunks = call_tool("search_docs", {"question": question, "paper_ids": s.selected_ids})
            s.question = question
            s.feedback = []
            s.answer = get_answer(question, s.chunks, "", [])

# 4. Show answer and improve it with feedback
if s.answer:
    st.subheader("Answer")
    st.write(s.answer)

    feedback = st.text_input("Feedback to improve the answer")
    if st.button("Improve answer") and feedback:
        s.feedback.append(feedback)
        with st.spinner("Improving answer..."):
            s.answer = get_answer(s.question, s.chunks, s.answer, s.feedback)
        st.rerun()

# 5. Delete everything
st.divider()
if st.button("Clear all data"):
    call_tool("clear_data", {})
    for key in list(s.keys()):
        del s[key]
    st.rerun()