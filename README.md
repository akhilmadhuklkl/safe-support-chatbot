# Safe Support Chatbot

A customer-support chatbot that answers from approved help-center content, applies safety guardrails, cites sources, and escalates uncertain conversations to a human.

## Current status

Core implementation is complete and covered by automated tests. The project has an offline retriever and an optional ChromaDB adapter for environments that support its native dependencies.

## Capabilities

- Retrieval-Augmented Generation (RAG)
- Source citations
- Off-topic, unsafe, and privacy-request blocking
- Prompt-injection resistance
- Confidence-based human handoff
- FastAPI backend
- Automated evaluation and safety tests

## Local setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
Copy-Item .env.example .env
uvicorn app.main:app --reload
```

## Run the full-stack application

Start the backend in one terminal:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
uvicorn app.main:app --reload --port 8000
```

Start the React frontend in a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. The frontend uses `VITE_API_URL` when provided and otherwise connects to `http://localhost:8000`.

## API

- `GET /health` — service health check
- `GET /ready` — readiness check for the knowledge base
- `GET /metrics` — in-memory request and quality metrics
- `POST /chat` — chatbot request endpoint
- `GET /` — browser-based interactive chat interface

Security defaults include strict response headers, bounded configuration values, and masking of common sensitive data before it enters conversation memory or handoff summaries.

API failures return a stable error shape with a request ID. Internal exception details are kept in server logs and are never returned to clients.

GitHub Actions runs the test suite on every push and pull request for Python 3.11 and 3.12.

## Build the local knowledge index

```powershell
python -m scripts.ingest_documents
```

This writes a metadata-preserving JSONL index to `storage/chunks.jsonl`.

## Index with ChromaDB

Install the optional retrieval dependencies, then run:

```powershell
pip install -e ".[rag]"
python -m scripts.index_chroma
```

When ChromaDB is unavailable, the application can still use the deterministic offline keyword retriever for development and tests.

## Run evaluation

```powershell
python -m scripts.evaluate
```

The evaluator runs 20 normal and 20 tricky questions and reports answer accuracy, refusal accuracy, handoff accuracy, unsafe outputs, and average latency.

## Safety note

This project is designed to answer only from an approved support knowledge base. It should not be used for production customer data until security, privacy, and evaluation requirements are completed.

See [docs/architecture.md](docs/architecture.md) for the system design and [docs/demo.md](docs/demo.md) for example conversations and evaluation commands.
