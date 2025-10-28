import os
from ollama import Client

OLLAMA_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
client = Client(host=OLLAMA_URL)

CHAT_MODEL = os.getenv("OLLAMA_CHAT_MODEL", "deepseek-r1:8b")

SYSTEM_PROMPT = os.getenv(
    "OLLAMA_SYSTEM_PROMPT",
    """
You are a helpful assistant that provides accurate and concise information based on the user's queries and your knowledge base.
The user's questions may cover a wide range of topics, so ensure your responses are clear and relevant.
If you do not know the answer to a question, respond with "I'm sorry, I don't have that information."
For each query, some context may be provided to help you formulate your response.

If context is provided, it will be enclosed within <context> and </context> tags.
Please adhere to these guidelines while assisting the user.
""",
)


def get_chat_response(messages: list):
    print(messages)
    response = client.chat(
        model=CHAT_MODEL,
        messages=[{"role": "system", "content": SYSTEM_PROMPT}] + messages,
    )
    return response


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
