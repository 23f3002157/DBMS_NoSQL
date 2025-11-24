# Knowledge Hub

FastAPI web app that lets you upload documents, manage user profiles, and ask RAG-powered questions. Files and user metadata live in MongoDB, chunks are embedded with Sentence Transformers, and FAISS stores the dense vectors. Questions are answered via the `https://aipipe.org/openai/v1` endpoint.

## Prerequisites

- Python 3.11+
- MongoDB running locally (update `MONGO_URI` otherwise)
- `faiss` compatible CPU (already handled by `faiss-cpu` wheel)
- `AIPIPE_API_KEY` from [aipipe.org](https://aipipe.org/)

## Setup

```bash
cd /Users/risshabsrinivas/Downloads/DBMS_NoSQL
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Create `.env` (optional, shown values are defaults):

```
MONGO_URI=mongodb://localhost:27017
MONGO_DB=rag_app
AIPIPE_API_KEY=sk-your-key
CHUNK_SIZE=800
CHUNK_OVERLAP=200
```

## Run

```bash
uvicorn app.main:app --reload
```

Visit `http://127.0.0.1:8000` for the UI or `http://127.0.0.1:8000/docs` for API docs.

## Features

- **File CRUD**: Upload (text/PDF) files, edit metadata, delete (removes GridFS entry, chunks, and FAISS vectors).
- **User CRUD**: Manage simple user records stored in MongoDB.
- **RAG Ask**: Query the knowledge base; FAISS retrieves relevant chunks, context sent to the LLM endpoint.
- **Persistent Vectors**: FAISS index persisted in `data/` and rebuilt from Mongo on startup if needed.

## Notes

- Uploaded binaries are stored in Mongo GridFS; a local copy is not saved.
- SentenceTransformer downloads the model the first time you run the app; expect a short delay.
- Ensure at least one document is loaded before testing the Ask workflow.

