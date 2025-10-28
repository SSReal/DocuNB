# FastAPI vector/chat proxy

This small FastAPI app provides two endpoints used in the local RAG experiment:

-   `POST /files` — ingest a document (id + content) into Postgres (stores embedding)
-   `DELETE /files` — delete document by id from the store
-   `POST /chat` — proxies chat messages to an Ollama server

Configuration (environment variables)

-   `POSTGRES_HOST`, `POSTGRES_PORT`, `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` — used to connect to the Postgres in the docker network. If `DATABASE_URL` is set it will be used instead.
-   `OLLAMA_URL` — base URL of your Ollama server (default: `http://localhost:11434`).
-   `EMBEDDING_URL` — optional embedding service URL; if not set the server uses a deterministic fallback embedding.
-   `EMBED_DIM` — embedding dimension used by deterministic fallback (default 64).

Quick start (inside the repo root)

1. Install dependencies (prefer inside a virtualenv):

```bash
pip install -r app/requirements.txt
```

2. Ensure the Postgres container is running and accessible from the FastAPI app. The docker-compose in this repo exposes Postgres as `db` in the same network; use the matching env vars or `DATABASE_URL`.

3. Run the app:

```bash
uvicorn app.server:app --host 0.0.0.0 --port 8000 --reload
```

Endpoints

-   POST /files

    -   Body: {"id": "mydoc", "content": "..."}
    -   Stores the document and an embedding in Postgres table `documents`.

-   POST /files
    -   Multipart form-data: `file` (required) and `id` (optional)
    -   Example (curl):

```bash
curl -X POST http://localhost:8000/files \
  -F "file=@/path/to/doc.txt" \
  -F "id=mydoc"
```

-   Stores the document content and an embedding in Postgres table `documents`.

-   DELETE /files

    -   Body: {"id": "mydoc"}
    -   Deletes the document from the database.

-   POST /chat
    -   Body: {"model": "<model>", "messages": [{"role":"user","content":"..."}]}
    -   Forwards the request to the configured Ollama server and returns the response.

Notes

-   The app stores embeddings as `double precision[]` (Postgres array) to avoid coupling to a specific `vector` size. If you prefer `pgvector` features, adjust `app/server.py` to create `vector(n)` and to use the `<->` distance operators.
