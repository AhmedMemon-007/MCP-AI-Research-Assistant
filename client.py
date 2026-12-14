import asyncio
from typing import TypedDict
from pathlib import Path
from fastmcp import Client
from dotenv import load_dotenv
from langchain_huggingface import ChatHuggingFace,HuggingFacePipeline
from langgraph.graph import StateGraph, START, END

load_dotenv()

llm = HuggingFacePipeline.from_model_id(
    model_id="Qwen/Qwen2.5-0.5B-Instruct",
    task="text-generation",
    pipeline_kwargs={"max_new_tokens": 300, "return_full_text": False},
)
model = ChatHuggingFace(llm=llm)

client = Client(Path("server.py"))  # starts server.py and talks to it


class State(TypedDict):
    topic: str
    papers: list[dict]
    selected_ids: list[str]
    question: str
    chunks: list[str]
    answer: str
    feedback: list[str]
    done: bool


# 1. Search arXiv for the topic
async def find_papers(state: State):
    result = await client.call_tool("get_info", {"topic": state["topic"]})
    return {"papers": result.data}


# 2. Show papers and let the user pick
async def select_papers(state: State):
    for i, paper in enumerate(state["papers"], start=1):
        print(i, paper["title"])
    choice = input("Pick papers (e.g. 1,3): ")
    ids = [state["papers"][int(n) - 1]["id"] for n in choice.split(",")]
    return {"selected_ids": ids}


# 3. Download picked papers and make embeddings
async def download(state: State):
    for paper_id in state["selected_ids"]:
        await client.call_tool("download_papers", {"paper_id": paper_id})
    await client.call_tool("vectorise_docs", {"folder": "research_papers"})
    return {}


# 4. Ask a question and get the closest text
async def retrieve(state: State):
    question = input("\nYour question: ")
    result = await client.call_tool(
        "search_docs", {"question": question, "paper_ids": state["selected_ids"]}
    )
    return {"question": question, "chunks": result.data}


# 5. LLM answers using the text, last answer and feedback
async def answer(state: State):
    context = "\n\n".join(state["chunks"])
    feedback = "\n".join(state.get("feedback", []))

    prompt = f"""Answer the question using only the context below.

Context:
{context}

Question: {state["question"]}

Your previous answer:
{state.get("answer", "")}

User feedback on previous answers (follow it):
{feedback}"""

    result = await model.ainvoke(prompt)
    print("\n" + result.text)
    return {"answer": result.text}


# 6. Human gives feedback or exits
async def get_feedback(state: State):
    text = input("\nFeedback (or 'exit'): ")
    if text.strip().lower() == "exit":
        return {"done": True}
    return {"feedback": state.get("feedback", []) + [text], "done": False}


def next_step(state: State):
    if state["done"]:
        return END
    return "answer"


graph = StateGraph(State)
graph.add_node("find_papers", find_papers)
graph.add_node("select_papers", select_papers)
graph.add_node("download", download)
graph.add_node("retrieve", retrieve)
graph.add_node("answer", answer)
graph.add_node("feedback", get_feedback)

graph.add_edge(START, "find_papers")
graph.add_edge("find_papers", "select_papers")
graph.add_edge("select_papers", "download")
graph.add_edge("download", "retrieve")
graph.add_edge("retrieve", "answer")
graph.add_edge("answer", "feedback")
graph.add_conditional_edges("feedback", next_step)

app = graph.compile()


async def main():
    topic = input("Topic: ")
    async with client:
        await app.ainvoke({"topic": topic, "feedback": []})
        result = await client.call_tool("clear_data", {})   # erase everything after exit
        print(result.data)


asyncio.run(main())