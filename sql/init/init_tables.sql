CREATE TABLE IF NOT EXISTS notebooks (
    id TEXT PRIMARY KEY,
    title TEXT,
    description TEXT,
    created_at TIMESTAMP DEFAULT NOW(),
    metadata JSONB DEFAULT '{}'::jsonb
);

CREATE TABLE IF NOT EXISTS files (
    id TEXT PRIMARY KEY,
    notebook_id TEXT REFERENCES notebooks(id),
    filename TEXT,
    content_type TEXT,
    metadata JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS chunks (
    id TEXT PRIMARY KEY,
    notebook_id TEXT REFERENCES notebooks(id),
    file_id TEXT REFERENCES files(id),
    content TEXT,
    embedding VECTOR(768),
    metadata JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS chats (
    message_id TEXT PRIMARY KEY,
    notebook_id TEXT DEFAULT '__deleted' REFERENCES notebooks(id) ON DELETE SET DEFAULT,
    chat_id TEXT,
    message_role TEXT,
    content TEXT,
    created_at TIMESTAMP DEFAULT NOW(),
    metadata JSONB DEFAULT '{}'::jsonb
);


CREATE INDEX IF NOT EXISTS idx_chunks_embedding 
    ON chunks USING hnsw(embedding vector_cosine_ops)
    WITH (m = 16, ef_construction = 200);

CREATE INDEX IF NOT EXISTS idx_chats_chat_id_created_at
    ON chats (chat_id, created_at);

CREATE INDEX IF NOT EXISTS idx_files_notebook_id
    ON files (notebook_id);

CREATE INDEX IF NOT EXISTS idx_chunks_notebook_id
    ON chunks (notebook_id);


