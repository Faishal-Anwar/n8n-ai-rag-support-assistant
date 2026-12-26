-- =============================================================================
-- Enterprise AI RAG Knowledge & Support Assistant — PostgreSQL Schema
-- =============================================================================

CREATE TABLE IF NOT EXISTS kb_documents (
    id SERIAL PRIMARY KEY,
    title VARCHAR(255) NOT NULL UNIQUE,
    category VARCHAR(100) NOT NULL DEFAULT 'policy',
    page_count INTEGER NOT NULL DEFAULT 1,
    chunk_count INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS kb_chunks (
    id SERIAL PRIMARY KEY,
    document_id INTEGER NOT NULL REFERENCES kb_documents(id) ON DELETE CASCADE,
    doc_title VARCHAR(255) NOT NULL,
    page_number INTEGER NOT NULL DEFAULT 1,
    chunk_index INTEGER NOT NULL DEFAULT 0,
    content TEXT NOT NULL,
    tokens JSONB NOT NULL DEFAULT '[]'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS support_queries (
    id SERIAL PRIMARY KEY,
    user_email VARCHAR(255) NOT NULL DEFAULT 'customer@client.io',
    channel VARCHAR(64) NOT NULL DEFAULT 'web_widget',
    question TEXT NOT NULL,
    answer TEXT NOT NULL,
    confidence NUMERIC(5, 3) NOT NULL DEFAULT 0,
    resolution_status VARCHAR(32) NOT NULL CHECK (resolution_status IN ('ANSWERED_GROUNDED', 'ESCALATED_HUMAN')),
    citations JSONB NOT NULL DEFAULT '[]'::jsonb,
    escalation_reason TEXT,
    synthesis_mode VARCHAR(64) NOT NULL DEFAULT 'grounded_extractive',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS workflow_errors (
    id SERIAL PRIMARY KEY,
    workflow_name VARCHAR(255) NOT NULL,
    execution_id VARCHAR(128),
    failed_node VARCHAR(255),
    error_message TEXT NOT NULL,
    alert_sent BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
