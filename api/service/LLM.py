import json
import os
from typing import List, override
from fastapi import UploadFile
from ollama import ChatResponse, Client, Message
from pydantic import BaseModel

from utils import get_file_content

OLLAMA_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
client = Client(host=OLLAMA_URL)

CHAT_MODEL = os.getenv("OLLAMA_CHAT_MODEL", "deepseek-r1:latest")

SYSTEM_PROMPT_RAG = os.getenv(
    "OLLAMA_SYSTEM_PROMPT_RAG",
    """
You are a helpful assistant that provides accurate and concise information based on the user's queries and your knowledge base.
The user's questions may cover a wide range of topics, so ensure your responses are clear and relevant.
If you do not know the answer to a question, respond with "I'm sorry, I don't have that information."
For each query, some context may be provided to help you formulate your response.

If context is provided, it will be enclosed within <context> and </context> tags.

!!!!!IMPORTANT!!!!!!!!!!!!!!!
DON'T REFER TO THE CONTEXT AS "the provided context" OR "the above context" OR SIMILAR PHRASES.
INSTEAD, INCORPORATE THE INFORMATION SEAMLESSLY INTO YOUR RESPONSE AS IF IT IS PART OF YOUR KNOWLEDGE.

IT IS NOT PROVIDED TO YOU, IT IS PART OF WHAT YOU KNOW NOW.

DON'T START YOUR RESPONSE WITH PHRASES LIKE "BASED ON THE PROVIDED CONTEXT" OR "ACCORDING TO THE CONTEXT", "ACCORDING TO THE INFORMATION ABOVE", OR SIMILAR PHRASES.
JUST ANSWER THE QUESTION DIRECTLY USING THE INFORMATION.
!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
""",
)


class FileContent(BaseModel):
    filename: str
    content: str

    @classmethod
    def from_file(cls, file: UploadFile):
        return cls(
            filename=file.filename or "unnamed_file",
            content=get_file_content(file),
        )

    @classmethod
    def from_link(cls, link: str, content: str):
        return cls(filename=link, content=content)


def get_chat_response(messages: list):
    response = client.chat(
        model=CHAT_MODEL,
        messages=[{"role": "system", "content": SYSTEM_PROMPT_RAG}] + messages,
    )
    return response


SYSTEM_PROMPT_TITLE_DESC = os.getenv(
    "OLLAMA_SYSTEM_PROMPT_TITLE_DESC",
    """
You are an intelligent summarizer that extracts a concise title and a brief description from the provided file contents.
Given the contents of a multiple files concatenated, your task is to generate:
1. A title that captures the overall theme or subject of the files.
2. A short description (1-2 sentences) that summarizes the key points or purpose of the files.

Don't make up any information; base the title and description solely on the provided content.
This is meant as a preface to the contents of the files, so keep it relevant and to the point.

Don't refer to the files as "these files" or similar; the whole content is just one entity 'notebook' for you to summarize.
DON'T mention the names of the files themselves in the title or description.

Here are the contents of the files:\n\n
""",
)


class TitleDescResponse(BaseModel):
    title: str
    description: str


class ResponseWithContent(ChatResponse):
    content: str


def get_title_and_desc(file_contents: List[FileContent]):
    combined_content = "\n\n".join(
        [f"Filename: {fc.filename}\nContent:\n{fc.content}" for fc in file_contents]
    )
    messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT_TITLE_DESC,
        },
        {
            "role": "user",
            "content": combined_content,
        },
    ]
    print(TitleDescResponse.model_json_schema())
    response = client.chat(
        model=CHAT_MODEL,
        messages=messages,
        format=TitleDescResponse.model_json_schema(),
    )
    jsonRes = json.loads(response.message.content or '{"title": "", "description": ""}')
    return TitleDescResponse.model_validate(jsonRes)


if __name__ == "__main__":
    # Quick manual test when running the module directly.
    sample_messages = [
        {"role": "system", "content": "You are a helpful assistant."},
        {"role": "user", "content": "Hello, how are you?"},
    ]
    try:
        resp = get_chat_response(sample_messages)
        print("Chat response:", resp)
    except Exception as e:
        print("Failed to fetch chat response:", e)
