# DocuNB: RAG for the masses

DocuNB is a completely offline system based on Docker that allows you to host your own RAG-n-chat models with ease and completely private by design.

-   All LLM models run offline on Ollama (set up this separately).
-   Automatic conversion of pdfs, docx files into text chunks.
-   Local vector store for RAG.
-   Isolated RAG islands (notebooks) with their own files and chats.

## Setting up

### Ollama

DocuNB depends on ollama running on your machine already in order to work.
Please set up ollama and download at least two models (1 embedding model and 1 chat model).

### Docker

Docker needs to be installed in your system, along with docker compose.

### Env file

1. Copy the .env.sample file as .env
2. Modify and add your own passwords.

### Starting compose project

```bash
docker compose up
```

## Web UI

The web UI is available on the host at port 3000. (configurable via docker-compose file)

![Web UI](assets/FullUI.png)

### Notebooks View

![Notebooks View](assets/Notebooks.png)

Users can view the already existing notebooks and create new ones by uploading files.

The title and description can be provided or generated automatically based on the uploaded file content.

### Files View

![Files View](assets/FilesView.png)

The users can view the files uploaded in the selected notebook.
They can also add new files to the notebook.

### Chat View

![Chat View](assets/Chat.png)

The users can chat with the LLM of their choice using the Chat view.
The files uploaded in the selected notebook are automatically included using RAG.

## API

The API is also exposed to localhost at port 9999. (configurable via docker-compose file)
