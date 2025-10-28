# DocuNB — Local RAG (Retrieval-Augmented Generation) Demo

A minimal, self-contained demo showing a local RAG pipeline: document ingestion, vector embeddings stored in Postgres (pgvector), and a small FastAPI-based API that performs retrieval and prompts a local LLM.

This repository is intended as a development / learning project rather than a production-ready product. It demonstrates how to store text chunks and their embeddings locally and run simple retrieval-augmented generation workflows.

## Key features

-   Ingest files (text, PDF, DOCX) and split into chunks
-   Generate and persist embeddings for chunks in Postgres with pgvector
-   HNSW similarity search via pgvector
-   Simple FastAPI service exposing notebook/file/chunk management and a chat/search endpoint
-   Example Docker Compose stack for local testing

## Repo layout

-   `api/` — FastAPI application and helper modules
    -   `server.py` — API routes and handlers
    -   `embedding.py` — embedding generation helpers
    -   `LLM.py` — local LLM client / chat wrapper
    -   `utils.py` — file parsing, chunking helpers
    -   `requirements.txt`, `Dockerfile`
-   `api/database/` — DB client and Pydantic/ORM models
    -   `client.py` — Postgres client wrapper used by the API
    -   `models.py` — DB models / schemas
-   `sql/init/` — SQL used to initialize the Postgres DB (pgvector enable + tables)
-   `data/` — project data and local db files (not checked-in DB credentials)
-   `docker-compose.yml` — compose stack for Postgres (pgvector) + API
-   `README.md` — this file

## Quick start (using Docker)

1. Copy the environment sample (if present) and update values as needed:

```sh
cp .env.sample .env
# edit .env and fill database password, host settings, etc.
```

2. Build and start the stack:

```sh
docker compose up --build
```

This should start:

-   A Postgres instance with the `pgvector` extension enabled and tables created via the SQL in `sql/init/`.
-   The API service (FastAPI) — the container maps the internal FastAPI port to the host per `docker-compose.yml` (commonly 9999 -> 8000).

3. Open the API docs (if enabled) or test endpoints with curl/Postman at the configured host/port (e.g. `http://localhost:9999`).

## API overview

The API exposes endpoints for managing notebooks, files, chunks and chat. See `api/server.py` for implementation details. Example endpoints (implementation may vary):

-   `GET /hello` — health check
-   `GET /notebooks` — list notebooks
-   `POST /notebooks` — create a notebook (multipart upload supported)
-   `POST /notebooks/{notebook_id}/files` — attach files to a notebook
-   `GET /notebooks/{notebook_id}/files` — list files for a notebook
-   `GET /notebooks/{notebook_id}/chunks` — list chunks for a notebook
-   `GET /files/{file_id}/chunks` — list chunks for a file
-   `DELETE /files/{file_id}` — delete file and chunks
-   `DELETE /notebooks/{notebook_id}` — delete notebook and contents
-   `POST /chat` — provide a query; server retrieves similar chunks and forwards context to the LLM client

Note: some routes in current code use colon-style params (e.g. `/notebooks/:notebook_id`) — FastAPI uses `{notebook_id}`. If you see colon-style routes, update them to FastAPI path param syntax before using in production.

## Database initialization

SQL files used for DB setup are under `sql/init/`:

-   `enable_vector.sql` — enables the `pgvector` extension
-   `init_tables.sql` — creates `notebooks`, `files`, `chunks` and vector column definitions (e.g. `VECTOR(768)`)

If you change your embedding model or vector dimension, update the SQL definitions and any index definitions accordingly.

## Embeddings and LLM

-   Embeddings are produced by `api/embedding.py`. The current code assumes a local embedding model or client; check the implementation to see which service is invoked (for example, Ollama, local model, or remote API).
-   `api/LLM.py` wraps calls to a local LLM (or configured LLM backend) to produce chat responses from a prompt built using retrieved chunks.

## Development notes

-   To iterate on the API code, edit files under `api/` and rebuild the API container.
-   To inspect data, connect to the Postgres container (port 5432) from your host or use `psql` inside the running container.
-   Error handling and authentication are minimal — this is a demo. Add proper auth, rate-limiting and input validation for production use.

## Caveats / TODOs

-   Fix FastAPI path parameter style if colon-style params are present in `api/server.py`.
-   Improve error handling and input validation.
-   Add tests for chunking, embedding storage and retrieval logic.
-   Add a small README or inline docs under `api/` describing how to configure the embedding/LLM backend.

## Files of interest

-   `docker-compose.yml` — compose stack for local testing
-   `api/server.py` — API routes
-   `api/embedding.py` — embedding generation
-   `api/LLM.py` — LLM client
-   `api/utils.py` — file parsing and helpers
-   `api/database/client.py` — DB client wrapper
-   `sql/init/init_tables.sql` — table definitions and vector size
