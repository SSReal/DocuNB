# UI for Local RAG

This is a small React + TypeScript UI for the Local RAG project. It calls the backend API service running in the same docker-compose network.

Quick run (from project root):

```bash
docker compose up --build
```

The UI will be available on http://localhost:3000 and talks to the API at the compose hostname `api` on port 8000.
