import datetime
import json
from os import link
from re import L
from typing import List, Optional
from uuid import uuid4
from fastapi import Depends, FastAPI, File, HTTPException, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from openai import BaseModel
from service.LLM import get_chat_response
from database.models import ChatMessage, ChunkMetadata
from database.client import get_db
from database.client import DatabaseClient
from utils import get_file_content
from service.embedding import get_embedding


app = FastAPI()

# Allow local UI origins (Vite/dev or nginx container on localhost:3000). Using a small allow-list for local development.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChunkOut(BaseModel):
    id: str
    notebook_id: str
    file_id: str
    content: str
    created_at: Optional[datetime.datetime] = None
    metadata: ChunkMetadata


class ChunksResponse(BaseModel):
    data: List[ChunkOut]


class SearchResultOut(ChunkOut):
    cosine_distance: Optional[float] = None


class SearchResponse(BaseModel):
    results: List[SearchResultOut]


@app.get("/hello")
def hello_world():
    return {"message": "Hello, World!"}


@app.get("/notebooks")
def get_notebooks(db: DatabaseClient = Depends(get_db)):
    return {"data": db.get_all_notebooks()}


@app.get("/notebooks/{notebook_id}")
def get_notebook_by_id(notebook_id: str, db: DatabaseClient = Depends(get_db)):
    notebook = db.get_notebook_by_id(notebook_id)
    if notebook:
        return {"data": notebook}
    return HTTPException(status_code=404, detail="Notebook not found")


@app.get("/notebooks/{notebook_id}/files")
def get_files_for_notebook(notebook_id: str, db: DatabaseClient = Depends(get_db)):
    files = db.get_files_for_notebook(notebook_id)
    if files:
        return {"data": files}
    return HTTPException(status_code=404, detail="No files found for this notebook")


@app.post("/notebooks")
def create_notebook(
    title: Optional[str] = None,
    description: Optional[str] = None,
    files: Optional[List[UploadFile]] = File(None),
    links: Optional[List[str]] = None,
    db: DatabaseClient = Depends(get_db),
):
    nb_id = str(uuid4())
    return db.create_notebook(
        id=nb_id,
        title=title,
        description=description,
        files=files or [],
        links=links or [],
    )


@app.post("/notebooks/{notebook_id}/files")
def add_files_to_notebook(
    notebook_id: str,
    files: Optional[List[UploadFile]] = File(None),
    links: Optional[List[str]] = None,
    db: DatabaseClient = Depends(get_db),
):
    if not db.get_notebook_by_id(notebook_id):
        return HTTPException(status_code=404, detail="Notebook not found")

    ids = db.add_files_to_notebook(notebook_id, files or [], links or [])
    return Response(status_code=201, content=json.dumps({"data": ids}))


@app.delete("/notebooks/{notebook_id}")
def delete_notebook(notebook_id: str, db: DatabaseClient = Depends(get_db)):
    if not db.get_notebook_by_id(notebook_id):
        return HTTPException(status_code=404, detail="Notebook not found")

    db.delete_notebook(notebook_id)
    return {"detail": "Notebook and its files deleted successfully"}


@app.get("/files/{file_id}/chunks", response_model=ChunksResponse)
def get_file_chunks(file_id: str, db: DatabaseClient = Depends(get_db)):
    return {"data": db.get_chunks_for_file(file_id)}


@app.get("/notebooks/{notebook_id}/chunks", response_model=ChunksResponse)
def get_notebook_chunks(notebook_id: str, db: DatabaseClient = Depends(get_db)):
    return {"data": db.get_chunks_for_notebook(notebook_id)}


@app.get("/notebooks/{notebook_id}/chats")
def get_chats_for_notebook(notebook_id: str, db: DatabaseClient = Depends(get_db)):
    # returns list of { chat_id, last_at }
    chats = db.get_chats_for_notebook(notebook_id)
    return {"data": chats}


@app.get("/search", response_model=SearchResponse)
def search_files(query: str, notebook_id: str, db: DatabaseClient = Depends(get_db)):
    embedding = get_embedding(query)
    # Perform a similarity search in the database using the embedding
    results = db.search_similar_chunks(
        notebook_id=notebook_id, embedding=embedding.embeddings[0], limit=3
    )
    return {"results": results}


@app.delete("/files/chunk/{chunk_id}")
def delete_chunk(chunk_id: str, db: DatabaseClient = Depends(get_db)):
    if not db.chunk_exists(chunk_id):
        return HTTPException(status_code=404, detail="Chunk not found")

    db.delete_chunk(chunk_id)
    return {"detail": "Chunk deleted successfully"}


@app.delete("/files/{file_id}")
def delete_file(file_id: str, db: DatabaseClient = Depends(get_db)):
    file = db.get_file_by_id(file_id)
    if not file:
        return HTTPException(status_code=404, detail="File not found")

    chunks = db.read_chunks_for_file(file_id)
    if not chunks:
        return HTTPException(status_code=404, detail="File chunks not found")

    for chunk in chunks:
        db.delete_chunk(chunk.id)

    # delete the actual file from the filesystem
    import os

    filename = f"/data/uploaded_files/{file.id}_{file.filename}"
    if os.path.exists(filename):
        os.remove(filename)

    return {"detail": "File and its chunks deleted successfully"}


@app.post("/chat")
def post_chat_message(
    message: ChatMessage,
    db: DatabaseClient = Depends(get_db),
):
    # Store the chat message in the database
    inserted = db.create_chat_message(message)
    context = (
        "\n<context>"
        + "\n".join(
            [
                chunk.content
                for chunk in db.search_similar_chunks(
                    message.notebook_id,
                    get_embedding(message.content).embeddings[0],
                    limit=3,
                )
            ]
        )
        + "</context>"
    )
    inserted_with_context = ChatMessage(
        message_id=inserted.message_id,
        notebook_id=inserted.notebook_id,
        chat_id=inserted.chat_id,
        message_role=inserted.message_role,
        content=inserted.content + context,
        metadata=inserted.metadata,
        created_at=inserted.created_at,
    )
    history = db.get_history(inserted_with_context.chat_id)
    history.append(inserted_with_context)

    response = get_chat_response(
        messages=[{"role": msg.message_role, "content": msg.content} for msg in history]
    )

    assistant_message = ChatMessage(
        message_id="",
        notebook_id=inserted.notebook_id,
        chat_id=inserted.chat_id,
        message_role="assistant",
        content=str(response.message.content),
        metadata={},
    )

    assistant_message = db.create_chat_message(assistant_message)

    return {"response": assistant_message, "chat_id": inserted.chat_id}


@app.get("/chat/{chat_id}")
def get_chat_history(
    chat_id: str,
    db: DatabaseClient = Depends(get_db),
):
    history = db.get_history(chat_id)
    return {"data": history}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
