import uuid
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from langchain_core.messages import AIMessage, HumanMessage
from pydantic import BaseModel, Field

from backend.config import GROQ_API_KEY
from backend.graph.workflow import build_workflow
from backend.rag.retriever import build_retriever

app = FastAPI(title="TechFlow Customer Support Bot", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

workflow = None


class ChatRequest(BaseModel):
    message: str
    session_id: str | None = None
    customer_email: str | None = None


class ChatResponse(BaseModel):
    reply: str
    session_id: str
    active_agent: str
    intent: str | None = None
    resolution: str | None = None
    tool_calls: list[dict[str, Any]] = Field(default_factory=list)
    rag_queries: list[dict[str, Any]] = Field(default_factory=list)


@app.on_event("startup")
def startup():
    global workflow
    if not GROQ_API_KEY:
        print("WARNING: GROQ_API_KEY not set. Set it in .env before chatting.")
    build_retriever()
    workflow = build_workflow()


@app.get("/health")
def health():
    return {"status": "ok", "groq_configured": bool(GROQ_API_KEY)}


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    if not GROQ_API_KEY:
        raise HTTPException(status_code=503, detail="GROQ_API_KEY is not configured")

    session_id = request.session_id or str(uuid.uuid4())
    config = {"configurable": {"thread_id": session_id}}

    input_state: dict[str, Any] = {
        "messages": [HumanMessage(content=request.message)],
    }
    if request.customer_email:
        input_state["customer_email"] = request.customer_email

    try:
        result = workflow.invoke(input_state, config)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    last_ai = None
    for msg in reversed(result["messages"]):
        if isinstance(msg, AIMessage):
            last_ai = msg
            break

    reply = last_ai.content if last_ai else "I'm sorry, I couldn't process that request. Please try again."

    return ChatResponse(
        reply=reply,
        session_id=session_id,
        active_agent=result.get("active_agent", "greeter"),
        intent=result.get("intent"),
        resolution=result.get("resolution"),
        tool_calls=result.get("tool_calls_log", []),
        rag_queries=result.get("rag_queries_log", []),
    )
