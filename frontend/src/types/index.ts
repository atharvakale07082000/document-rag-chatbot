/**
 * TypeScript type definitions for Document Chatbot
 */

export interface Document {
    id: string;
    filename: string;
    file_type: string;
    file_size: number;
    status: 'uploading' | 'processing' | 'ready' | 'failed';
    chunk_count: number;
    error_message?: string;
    session_id: string;
    created_at: string;
    updated_at: string;
}

export interface DocumentUploadResponse {
    id: string;
    filename: string;
    status: string;
    message: string;
}

export interface ChatSource {
    document_id: string;
    document_name: string;
    chunk_id?: string;
    page_number?: number;
    relevance_score: number;
}

export interface ChatMessage {
    id: string;
    conversation_id: string;
    role: 'user' | 'assistant' | 'system';
    content: string;
    sources: ChatSource[];
    created_at: string;
}

export interface Conversation {
    id: string;
    session_id: string;
    title: string;
    document_ids: string[];
    message_count: number;
    created_at: string;
    updated_at: string;
}

export interface ChatRequest {
    question: string;
    session_id: string;
    conversation_id?: string;
    document_ids?: string[];
}

export interface SSEToken {
    token: string;
}

export interface SSEDone {
    conversation_id: string;
    message_id: string;
    sources: ChatSource[];
}

export interface SSEError {
    error: string;
}
