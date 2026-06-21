# TechFlow Customer Support Bot

Multi-agent customer support chat system for TechFlow Electronics. Built with **LangGraph**, **Groq**, **FAISS RAG**, **FastAPI**, and **React**.

## Architecture

```
React UI (port 5173) → FastAPI (port 8000) → LangGraph
                                              ├── Greeter Agent (intent + customer lookup)
                                              ├── Retention Agent (offers + RAG)
                                              └── Processor Agent (account updates)
```

## Prerequisites

- Python 3.10+
- Node.js 18+
- [Groq API key](https://console.groq.com) (free tier)

## Setup

### 1. Backend

```bash
cd CustomerSupportBot
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env and set GROQ_API_KEY=your_key_here
```

### 2. Frontend

```bash
cd frontend
npm install
```

## Run

**Terminal 1 — Backend:**
```bash
source .venv/bin/activate
uvicorn backend.main:app --reload --port 8000
```

**Terminal 2 — Frontend:**
```bash
cd frontend
npm run dev
```

Open http://localhost:5173

## Test Scenarios

Use the sidebar quick-prompt buttons or run manually:

| Test | Email | Message | Expected Behavior |
|------|-------|---------|-----------------|
| 1. Money problems | `sarah.chen@email.com` | "hey can't afford the $13/month care+ anymore, need to cancel" | Greeter → Retention → pause/discount offer via `calculate_retention_offer` |
| 2. Phone overheating | `mike.rodriguez@email.com` | "this phone keeps overheating, want to return it and cancel everything" | Greeter → Retention → device replacement + return policy RAG |
| 3. Questioning value | `lisa.kim@email.com` | "paying for care+ but never used it, maybe just get rid of it?" | Greeter → Retention → Care+ benefits RAG + downgrade offer |
| 4. Technical help | any | "my phone won't charge anymore, tried different cables" | Greeter → tech support guidance (no retention pitch) |
| 5. Billing question | any | "got charged $15.99 but thought care+ was $12.99, what's the extra?" | Greeter → billing explanation (no retention pitch) |

Toggle the **Debug Panel** in the chat UI to see tool calls and RAG queries during the demo.

## Run Unit Tests

```bash
source .venv/bin/activate
python -m pytest backend/tests/test_tools.py -v
```

## Project Structure

```
CustomerSupportBot/
├── backend/
│   ├── main.py              # FastAPI /chat endpoint
│   ├── config.py            # Paths and env config
│   ├── graph/
│   │   ├── workflow.py      # LangGraph multi-agent workflow
│   │   ├── state.py         # Conversation state
│   │   └── prompts.py       # Agent system prompts
│   ├── tools/
│   │   └── customer_tools.py  # Required LangChain tools
│   └── rag/
│       └── retriever.py     # FAISS + sentence-transformers
├── frontend/                # React chat UI
├── customers.csv
├── retention_rules.json
└── policy_documents/
```

## Tools (Required)

- `get_customer_data(email)` — loads profile from `customers.csv`
- `calculate_retention_offer(tier, reason)` — offers from `retention_rules.json`
- `update_customer_status(customer_id, action)` — logs to `customer_actions.log`
- `search_policy_docs(query)` — RAG over policy markdown files

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `GROQ_API_KEY` | — | Required for chat |
| `GROQ_MODEL` | `llama-3.3-70b-versatile` | Groq model name |

Use `llama-3.1-8b-instant` if you hit free-tier rate limits during development.

## Demo Tips (Loom Video)

1. Show the agent badge changing (Greeter → Retention → Processor)
2. Open the debug panel to show tool calls and RAG chunks
3. Walk through all 5 test scenarios
4. Explain the LangGraph routing: intent classification → agent handoff → tool execution
