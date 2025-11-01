import os
from .LLM import client

EMBEDDING_MODEL = os.getenv("OLLAMA_EMBEDDING_MODEL", "embeddinggemma:300m")


def get_embedding(text: str):
    return client.embed(
        model=EMBEDDING_MODEL,
        input=text,
    )


if __name__ == "__main__":
    # Quick manual test when running the module directly.
    sample = "The quick brown fox jumps over the lazy dog"
    try:
        emb = get_embedding(sample)

    except Exception as e:
        print("Failed to fetch embedding:", e)
