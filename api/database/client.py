import os
import json
from typing import Sequence, List, Optional
from uuid import uuid4

from fastapi import UploadFile
from langchain_text_splitters import RecursiveCharacterTextSplitter
import psycopg2
from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv

from service.LLM import FileContent, get_title_and_desc
from service.embedding import get_embedding
from utils import extract_text_from_link, get_file_content
from database.models import ChatMessage, Chunk, File, Notebook, SearchResult


load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), "../../.env"))

DATABASE_URL = "postgresql://{user}:{password}@{host}:{port}/{db_name}".format(
    user=os.getenv("POSTGRES_USER", "postgres"),
    password=os.getenv("POSTGRES_PASSWORD", "password"),
    host=os.getenv("POSTGRES_HOST", "db"),
    port=os.getenv("POSTGRES_PORT", "5432"),
    db_name=os.getenv("POSTGRES_DB", "mydb"),
)


class DatabaseClient:
    def __init__(self):
        # Return rows as dictionaries so Pydantic can parse them directly
        self.conn = psycopg2.connect(DATABASE_URL)
        self.cursor = self.conn.cursor(cursor_factory=RealDictCursor)

    def _row_to_chunk(self, row: Optional[dict]) -> Optional[Chunk]:
        if row is None:
            return None
        # Let the Chunk model handle string->object conversion via its validators
        return Chunk.model_validate(row)

    def _rows_to_chunks(self, rows: Sequence[dict]) -> List[Chunk]:
        chunks: List[Chunk] = []
        for r in rows:
            c = self._row_to_chunk(r)
            if c is not None:
                chunks.append(c)
        return chunks

    def create_chunk(
        self,
        id: str,
        content: str,
        file_id: str,
        notebook_id: str,
        embedding: Sequence[float],
        metadata: str,
    ):
        # Store embedding/metadata as JSON text to preserve structure reliably
        emb_text = None if embedding is None else json.dumps(list(embedding))
        self.cursor.execute(
            "INSERT INTO chunks (id, content, file_id, notebook_id, embedding, metadata) VALUES (%s, %s, %s, %s, %s, %s)",
            (id, content, file_id, notebook_id, emb_text, metadata),
        )
        self.conn.commit()

    def read_chunk(self, doc_id: str) -> Optional[Chunk]:
        self.cursor.execute("SELECT * FROM chunks WHERE id = %s", (doc_id,))
        row = self.cursor.fetchone()
        return self._row_to_chunk(row)

    def read_all_chunks(self) -> List[Chunk]:
        self.cursor.execute("SELECT * FROM chunks")
        rows = self.cursor.fetchall()
        return self._rows_to_chunks(rows)

    def read_chunks_for_file(self, file_id: str) -> List[Chunk]:
        self.cursor.execute("SELECT * FROM chunks WHERE file_id = %s", (file_id,))
        rows = self.cursor.fetchall()
        return self._rows_to_chunks(rows)

    def create_file(
        self,
        id: str,
        notebook_id: str,
        content_type: str,
        metadata: dict = {},
        file: Optional[UploadFile] = None,
        content: str = "",
    ):
        if file is None and content is None:
            raise ValueError("Either file or content must be provided")

        if file is not None:
            # file takes precedence over content
            content = get_file_content(file)
            filename = file.filename or ".txt"
            with open(f"/data/uploaded_files/{id}_{filename}", "wb") as f:
                file.file.seek(0)
                f.write(file.file.read())
        else:
            filename = f"{id}.txt"
            with open(f"/data/uploaded_files/{filename}", "w", encoding="utf-8") as f:
                f.write(content)

        # insert record into database
        self.cursor.execute(
            "INSERT INTO files (id, notebook_id, filename, content_type, metadata) VALUES (%s, %s, %s, %s, %s)",
            (id, notebook_id, filename, content_type, json.dumps(metadata)),
        )
        self.conn.commit()

        # read file content and store as chunks
        print("content of file:", content)
        return self.store_as_chunks(
            content,
            id=id,
            filename=id + filename,
            content_type=content_type,
            notebook_id=notebook_id,
        )

    def get_file_by_id(self, file_id: str) -> Optional[File]:
        self.cursor.execute("SELECT * FROM files WHERE id = %s", (file_id,))
        row = self.cursor.fetchone()
        if row:
            return File.model_validate(row)
        return None

    def get_files_for_notebook(self, notebook_id: str) -> List[File]:
        self.cursor.execute(
            "SELECT * FROM files WHERE notebook_id = %s", (notebook_id,)
        )
        files = [File.model_validate(f) for f in self.cursor.fetchall()]
        return files

    def get_chunks_for_file(self, file_id: str) -> List[Chunk]:
        self.cursor.execute("SELECT * FROM chunks WHERE file_id = %s", (file_id,))
        rows = self.cursor.fetchall()
        return self._rows_to_chunks(rows)

    def get_chunks_for_notebook(self, notebook_id: str) -> List[Chunk]:
        self.cursor.execute(
            "SELECT * FROM chunks WHERE notebook_id = %s", (notebook_id,)
        )
        rows = self.cursor.fetchall()
        return self._rows_to_chunks(rows)

    def update_notebook(
        self,
        id: str,
        title: Optional[str] = None,
        description: Optional[str] = None,
    ):
        if title is not None:
            self.cursor.execute(
                "UPDATE notebooks SET title = %s WHERE id = %s",
                (title, id),
            )
        if description is not None:
            self.cursor.execute(
                "UPDATE notebooks SET description = %s WHERE id = %s",
                (description, id),
            )
        self.conn.commit()

    def create_notebook(
        self,
        id: str,
        title: Optional[str] = None,
        description: Optional[str] = None,
        files: List[UploadFile] = [],
        links: List[str] = [],
    ):
        self.cursor.execute(
            "INSERT INTO notebooks (id, title, description) VALUES (%s, %s, %s)",
            (id, title, description),
        )
        self.conn.commit()
        all_chunks = []
        for file in files:
            file_id = str(uuid4())
            file_chunks = self.create_file(
                id=file_id,
                notebook_id=id,
                content_type=file.content_type or "unknown",
                file=file,
            )
            all_chunks.append({"file_id": file_id, "chunk_ids": file_chunks})

        link_contents = []
        for link in links:
            file_id = str(uuid4())
            link_content = extract_text_from_link(link)
            link_contents.append(link_content)
            file_chunks = self.create_file(
                id=file_id,
                notebook_id=id,
                content_type="text/plain",
                content=link_content,
                metadata={"source_link": link},
            )
            all_chunks.append({"file_id": file_id, "chunk_ids": file_chunks})

        if title is None or description is None:
            title_desc = get_title_and_desc(
                [FileContent.from_file(file) for file in files]
                + [
                    FileContent.from_link(link, link_contents[idx])
                    for idx, link in enumerate(links)
                ]
            )

            print(title_desc)

            if title is None:
                title = title_desc.title
            if description is None:
                description = title_desc.description

            self.update_notebook(id, title=title, description=description)

        return {
            "notebook_id": id,
            "title": title,
            "description": description,
            "files": all_chunks,
        }

    def get_all_notebooks(self) -> List[Notebook]:
        self.cursor.execute("SELECT * FROM notebooks")
        notebooks = [Notebook.model_validate(nb) for nb in self.cursor.fetchall()]
        return notebooks

    def get_notebook_by_id(self, id: str) -> Notebook | None:
        self.cursor.execute("SELECT * FROM notebooks WHERE id = %s", (id,))
        notebook = self.cursor.fetchone()

        if notebook:
            return Notebook.model_validate(notebook)

        return None

    def add_files_to_notebook(
        self, notebook_id: str, files: List[UploadFile] = [], links: List[str] = []
    ) -> List[dict]:
        all_chunks = []
        for file in files:
            file_id = str(uuid4())
            file_chunks = self.create_file(
                id=file_id,
                notebook_id=notebook_id,
                content_type=file.content_type or "unknown",
                file=file,
            )
            all_chunks.append({"file_id": file_id, "chunk_ids": file_chunks})

        for link in links:
            file_id = str(uuid4())
            link_content = extract_text_from_link(link)
            file_chunks = self.create_file(
                id=file_id,
                notebook_id=notebook_id,
                content_type="text/plain",
                content=link_content,
                metadata={"source_link": link},
            )
            all_chunks.append({"file_id": file_id, "chunk_ids": file_chunks})

        return all_chunks

    def delete_notebook(self, notebook_id: str):
        # First, delete associated chunks and files
        self.cursor.execute("DELETE FROM chunks WHERE notebook_id = %s", (notebook_id,))

        # Delete the files from filesystem
        self.cursor.execute(
            "SELECT id, filename FROM files WHERE notebook_id = %s", (notebook_id,)
        )
        for row in self.cursor.fetchall():
            filename = row["filename"]
            try:
                os.remove(f"/data/uploaded_files/{row["id"]}_{filename}")
            except FileNotFoundError:
                pass  # If the file doesn't exist, we can ignore it

        self.cursor.execute("DELETE FROM files WHERE notebook_id = %s", (notebook_id,))

        # Then, delete the notebook itself
        self.cursor.execute("DELETE FROM notebooks WHERE id = %s", (notebook_id,))
        self.conn.commit()

    def is_file_in_notebook(self, notebook_id: str, file_id: str) -> bool:
        self.cursor.execute(
            "SELECT 1 FROM files WHERE id = %s AND notebook_id = %s",
            (file_id, notebook_id),
        )
        return self.cursor.fetchone() is not None

    def delete_file_from_notebook(self, notebook_id: str, file_id: str):
        # First, delete associated chunks
        self.cursor.execute(
            "DELETE FROM chunks WHERE file_id = %s AND notebook_id = %s",
            (file_id, notebook_id),
        )
        # Delete the file from filesystem
        self.cursor.execute(
            "SELECT filename FROM files WHERE id = %s AND notebook_id = %s",
            (file_id, notebook_id),
        )
        row = self.cursor.fetchone()
        if row:
            filename = row["filename"]
            try:
                os.remove(f"/data/uploaded_files/{file_id}_{filename}")
            except FileNotFoundError:
                pass  # If the file doesn't exist, we can ignore it

        # Then, delete the file record from database
        self.cursor.execute(
            "DELETE FROM files WHERE id = %s AND notebook_id = %s",
            (file_id, notebook_id),
        )
        self.conn.commit()

    def search_similar_chunks(
        self, notebook_id: str, embedding: Sequence[float], limit: int = 3
    ) -> List[SearchResult]:
        emb_text = json.dumps(list(embedding))
        self.cursor.execute(
            """
            SELECT *,
            embedding <=> %s AS cosine_distance
            FROM chunks
            WHERE notebook_id = %s
            ORDER BY cosine_distance ASC
            LIMIT %s
            """,
            (emb_text, notebook_id, limit),
        )
        rows = self.cursor.fetchall()
        return [SearchResult.model_validate(row) for row in rows if row is not None]

    def delete_chunk(self, doc_id: str):
        self.cursor.execute("DELETE FROM chunks WHERE id = %s", (doc_id,))
        self.conn.commit()

    def chunk_exists(self, doc_id: str) -> bool:
        self.cursor.execute("SELECT 1 FROM chunks WHERE id = %s", (doc_id,))
        return self.cursor.fetchone() is not None

    def create_chat_message(self, message: ChatMessage) -> ChatMessage:
        message.message_id = str(uuid4())
        if not message.chat_id:
            message.chat_id = str(uuid4())
        self.cursor.execute(
            "INSERT INTO chats (message_id, notebook_id, chat_id, message_role, content, metadata) VALUES (%s, %s, %s, %s, %s, %s)",
            (
                message.message_id,
                message.notebook_id,
                message.chat_id,
                message.message_role,
                message.content,
                json.dumps(message.metadata),
            ),
        )
        self.conn.commit()
        return message

    def store_as_chunks(self, content: str, **file_metadata):
        chunker = RecursiveCharacterTextSplitter(chunk_size=512, chunk_overlap=50)
        chunks = chunker.split_text(content)
        chunk_ids = []
        for i, chunk in enumerate(chunks):
            curr_id = f"{file_metadata['id']}-{i}"
            embedding = get_embedding(chunk)
            self.create_chunk(
                id=curr_id,
                file_id=file_metadata["id"],
                notebook_id=file_metadata["notebook_id"],
                content=chunk,
                embedding=embedding.embeddings[0],
                metadata=json.dumps(
                    {
                        "content_type": file_metadata.get("content_type", "unknown"),
                        "chunk_index": i,
                        "file_id": str(file_metadata["id"]),
                    }
                ),
            )
            chunk_ids.append(curr_id)
        return chunk_ids

    def get_history(self, chat_id: str) -> List[ChatMessage]:
        self.cursor.execute(
            "SELECT * FROM chats WHERE chat_id = %s ORDER BY created_at ASC",
            (chat_id,),
        )
        rows = self.cursor.fetchall()
        return [ChatMessage.model_validate(row) for row in rows if row is not None]

    def get_chats_for_notebook(self, notebook_id: str):
        """
        Return a list of chats (chat_id and last message timestamp) for the given notebook,
        ordered by most-recent activity.
        """
        self.cursor.execute(
            "SELECT chat_id, MAX(created_at) AS last_at FROM chats WHERE notebook_id = %s GROUP BY chat_id ORDER BY last_at DESC",
            (notebook_id,),
        )
        rows = self.cursor.fetchall()
        # rows are RealDictCursor entries with chat_id and last_at
        return rows

    def close_connection(self):
        self.cursor.close()
        self.conn.close()


def get_db():
    return DatabaseClient()
