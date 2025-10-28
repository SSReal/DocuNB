import datetime
from pydantic import BaseModel, field_validator
from typing import Any, List, Optional
import json


class ChatMessage(BaseModel):
    notebook_id: str
    message_id: str
    chat_id: str
    message_role: str
    content: str
    metadata: dict
    created_at: Optional[datetime.datetime] = None


class Notebook(BaseModel):
    id: str
    title: Optional[str] = None
    description: Optional[str] = None
    created_at: Optional[datetime.datetime] = None
    metadata: dict


class File(BaseModel):
    id: str
    notebook_id: str
    filename: str
    content_type: str
    created_at: Optional[datetime.datetime] = None
    metadata: dict


class ChunkMetadata(BaseModel):
    content_type: str
    chunk_index: int
    file_id: str


class Chunk(BaseModel):
    id: str
    notebook_id: str
    file_id: str
    content: str
    embedding: List[float]
    created_at: Optional[datetime.datetime] = None
    metadata: ChunkMetadata

    @field_validator("embedding", mode="before")
    def _parse_embedding(cls, v: Any) -> Any:
        """Normalize embedding field to List[float]. Accepts lists/tuples or strings.

        Strings accepted:
        - JSON list: "[1, 2, 3]"
        - simple CSV or bracketed CSV: "1,2,3" or "[1,2,3]"
        """
        if v is None:
            return v
        if isinstance(v, (list, tuple)):
            try:
                return [float(x) for x in v]
            except Exception:
                raise ValueError("embedding sequence contains non-numeric values")

        if isinstance(v, str):
            s = v.strip()
            # try JSON
            try:
                parsed = json.loads(s)
                if isinstance(parsed, (list, tuple)):
                    return [float(x) for x in parsed]
            except Exception:
                pass

            cleaned = s.lstrip("[").rstrip("]").strip()
            if cleaned == "":
                return []
            parts = [p.strip() for p in cleaned.split(",")]
            try:
                return [float(p) for p in parts]
            except Exception:
                raise ValueError("embedding string is not a valid list of numbers")

        return v

    @field_validator("metadata", mode="before")
    def parse_metadata(cls, v: Any) -> Any:
        """Allow metadata to be provided as a JSON string or dict and normalize
        it to ChunkMetadata automatically.
        """
        if v is None:
            return v
        # If metadata is already a dict or ChunkMetadata, let pydantic coerce it.
        if isinstance(v, (dict, ChunkMetadata)):
            return v
        # If metadata comes in as a JSON string, parse it.
        if isinstance(v, str):
            try:
                parsed = json.loads(v)
                return parsed
            except Exception:
                # If JSON parsing fails, leave the raw string; validation will fail later
                return v
        return v


class SearchResult(Chunk):
    cosine_distance: float
