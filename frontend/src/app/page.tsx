'use client';

import React, { useState, useEffect, useRef } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Upload, Send, FileText, MessageSquare, Trash2, RefreshCw, Sparkles } from 'lucide-react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import {
    uploadDocument,
    getDocuments,
    getDocumentStatus,
    deleteDocument,
    createChatStream,
    getSessionId,
} from '@/lib/api';
import { formatFileSize, getFileIcon, cn } from '@/lib/utils';
import type { Document } from '@/types';

interface DisplayMessage {
    id: string;
    role: 'user' | 'assistant';
    content: string;
    isStreaming?: boolean;
}

// Animation variants
const fadeInUp = {
    initial: { opacity: 0, y: 20 },
    animate: { opacity: 1, y: 0 },
    exit: { opacity: 0, y: -10 }
};

const scaleIn = {
    initial: { opacity: 0, scale: 0.9 },
    animate: { opacity: 1, scale: 1 },
    exit: { opacity: 0, scale: 0.9 }
};

const slideInRight = {
    initial: { opacity: 0, x: 50 },
    animate: { opacity: 1, x: 0 },
    exit: { opacity: 0, x: -20 }
};

const slideInLeft = {
    initial: { opacity: 0, x: -50 },
    animate: { opacity: 1, x: 0 },
    exit: { opacity: 0, x: 20 }
};

const staggerContainer = {
    animate: {
        transition: {
            staggerChildren: 0.1
        }
    }
};

const pulseAnimation = {
    animate: {
        scale: [1, 1.05, 1],
        transition: {
            duration: 2,
            repeat: Infinity,
            ease: "easeInOut"
        }
    }
};

const shimmerAnimation = {
    animate: {
        backgroundPosition: ["200% 0", "-200% 0"],
        transition: {
            duration: 3,
            repeat: Infinity,
            ease: "linear"
        }
    }
};

// Loading dots component
const LoadingDots = () => (
    <motion.span className="loading-dots">
        {[0, 1, 2].map((i) => (
            <motion.span
                key={i}
                initial={{ opacity: 0.4, scale: 0.8 }}
                animate={{
                    opacity: [0.4, 1, 0.4],
                    scale: [0.8, 1, 0.8]
                }}
                transition={{
                    duration: 0.8,
                    repeat: Infinity,
                    delay: i * 0.2,
                    ease: "easeInOut"
                }}
            />
        ))}
    </motion.span>
);

// Streaming cursor component
const StreamingCursor = () => (
    <motion.span
        className="streaming-cursor"
        initial={{ opacity: 0 }}
        animate={{ opacity: [0, 1, 0] }}
        transition={{
            duration: 0.8,
            repeat: Infinity,
            ease: "easeInOut"
        }}
    >
        ▊
    </motion.span>
);

// Upload spinner with pulse
const UploadSpinner = () => (
    <motion.div
        className="upload-spinner"
        animate={{ rotate: 360 }}
        transition={{
            duration: 1,
            repeat: Infinity,
            ease: "linear"
        }}
    >
        <RefreshCw size={24} />
    </motion.div>
);

export default function HomePage() {
    // State
    const [sessionId, setSessionId] = useState<string>('');
    const [documents, setDocuments] = useState<Document[]>([]);
    const [messages, setMessages] = useState<DisplayMessage[]>([]);
    const [inputValue, setInputValue] = useState('');
    const [isLoading, setIsLoading] = useState(false);
    const [isUploading, setIsUploading] = useState(false);
    const [isDragging, setIsDragging] = useState(false);
    const [conversationId, setConversationId] = useState<string | null>(null);

    // Refs
    const messagesEndRef = useRef<HTMLDivElement>(null);
    const fileInputRef = useRef<HTMLInputElement>(null);
    const textareaRef = useRef<HTMLTextAreaElement>(null);
    const chatAbortRef = useRef<{ abort: () => void } | null>(null);

    // Initialize session
    useEffect(() => {
        const sid = getSessionId();
        setSessionId(sid);
        loadDocuments(sid);
    }, []);

    // Auto-scroll to bottom with smooth animation
    useEffect(() => {
        messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    }, [messages]);

    // Auto-expand textarea
    useEffect(() => {
        if (textareaRef.current) {
            textareaRef.current.style.height = 'auto';
            const newHeight = Math.min(textareaRef.current.scrollHeight, 200);
            textareaRef.current.style.height = `${newHeight}px`;
        }
    }, [inputValue]);

    // Load documents
    const loadDocuments = async (sid: string) => {
        try {
            const response = await getDocuments(sid);
            setDocuments(response.documents);
        } catch (error) {
            console.error('Failed to load documents:', error);
        }
    };

    // Poll document status
    const pollDocumentStatus = async (docId: string) => {
        let attempts = 0;
        const maxAttempts = 60;

        while (attempts < maxAttempts) {
            await new Promise(resolve => setTimeout(resolve, 5000));

            try {
                const status = await getDocumentStatus(docId);

                setDocuments((prev: Document[]) =>
                    prev.map((d: Document) =>
                        d.id === docId
                            ? { ...d, status: status.status as Document['status'], chunk_count: status.chunk_count }
                            : d
                    )
                );

                if (status.status === 'ready' || status.status === 'failed') {
                    break;
                }
            } catch {
                break;
            }

            attempts++;
        }
    };

    // Handle file upload
    const handleFileUpload = async (files: FileList | null) => {
        if (!files || files.length === 0) return;

        setIsUploading(true);

        for (const file of Array.from(files)) {
            try {
                const response = await uploadDocument(file, sessionId);

                const newDoc: Document = {
                    id: response.id,
                    filename: file.name,
                    file_type: file.name.split('.').pop() || '',
                    file_size: file.size,
                    status: 'processing',
                    chunk_count: 0,
                    session_id: sessionId,
                    created_at: new Date().toISOString(),
                    updated_at: new Date().toISOString(),
                };

                setDocuments((prev: Document[]) => [newDoc, ...prev]);
                pollDocumentStatus(response.id);
            } catch (error: unknown) {
                const errorMessage = error instanceof Error ? error.message : 'Unknown error';
                console.error('Upload failed:', error);
                alert(`Failed to upload ${file.name}: ${errorMessage}`);
            }
        }

        setIsUploading(false);
    };

    // Handle drag events
    const handleDragOver = (e: React.DragEvent) => {
        e.preventDefault();
        setIsDragging(true);
    };

    const handleDragLeave = () => {
        setIsDragging(false);
    };

    const handleDrop = (e: React.DragEvent) => {
        e.preventDefault();
        setIsDragging(false);
        handleFileUpload(e.dataTransfer.files);
    };

    // Handle document delete
    const handleDeleteDocument = async (docId: string) => {
        try {
            await deleteDocument(docId);
            setDocuments((prev: Document[]) => prev.filter((d: Document) => d.id !== docId));
        } catch (error: unknown) {
            const errorMessage = error instanceof Error ? error.message : 'Unknown error';
            alert(`Failed to delete: ${errorMessage}`);
        }
    };

    // Handle send message
    const handleSendMessage = async () => {
        if (!inputValue.trim() || isLoading) return;

        const question = inputValue.trim();
        setInputValue('');

        const userMessage: DisplayMessage = {
            id: `user-${Date.now()}`,
            role: 'user',
            content: question,
        };
        setMessages((prev: DisplayMessage[]) => [...prev, userMessage]);

        const assistantMessage: DisplayMessage = {
            id: `assistant-${Date.now()}`,
            role: 'assistant',
            content: '',
            isStreaming: true,
        };
        setMessages((prev: DisplayMessage[]) => [...prev, assistantMessage]);

        setIsLoading(true);

        const readyDocIds = documents
            .filter((d: Document) => d.status === 'ready')
            .map((d: Document) => d.id);

        const stream = createChatStream(
            question,
            sessionId,
            conversationId || undefined,
            readyDocIds.length > 0 ? readyDocIds : undefined
        );

        chatAbortRef.current = stream;

        stream.start(
            (token: string) => {
                setMessages((prev: DisplayMessage[]) =>
                    prev.map((m: DisplayMessage) =>
                        m.id === assistantMessage.id
                            ? { ...m, content: m.content + token }
                            : m
                    )
                );
            },
            (data: { conversation_id?: string }) => {
                if (data.conversation_id) {
                    setConversationId(data.conversation_id);
                }

                setMessages((prev: DisplayMessage[]) =>
                    prev.map((m: DisplayMessage) =>
                        m.id === assistantMessage.id
                            ? { ...m, isStreaming: false }
                            : m
                    )
                );
                setIsLoading(false);
                chatAbortRef.current = null;
            },
            (error: string) => {
                setMessages((prev: DisplayMessage[]) =>
                    prev.map((m: DisplayMessage) =>
                        m.id === assistantMessage.id
                            ? { ...m, content: `Error: ${error}`, isStreaming: false }
                            : m
                    )
                );
                setIsLoading(false);
                chatAbortRef.current = null;
            }
        );
    };

    // Handle key press
    const handleKeyPress = (e: React.KeyboardEvent) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            handleSendMessage();
        }
    };

    const readyDocCount = documents.filter((d: Document) => d.status === 'ready').length;

    return (
        <div className="app-container">
            {/* Sidebar */}
            <motion.aside
                className="sidebar"
                initial={{ x: -320 }}
                animate={{ x: 0 }}
                transition={{ type: "spring", stiffness: 100, damping: 20 }}
            >
                {/* Upload Section */}
                <section className="upload-section">
                    <motion.div
                        className={cn('upload-zone', isDragging && 'dragging')}
                        onDragOver={handleDragOver}
                        onDragLeave={handleDragLeave}
                        onDrop={handleDrop}
                        onClick={() => fileInputRef.current?.click()}
                        whileHover={{ scale: 1.02, borderColor: 'var(--color-accent)' }}
                        whileTap={{ scale: 0.98 }}
                        animate={isDragging ? {
                            scale: 1.05,
                            borderColor: 'var(--color-accent)',
                            boxShadow: '0 0 30px var(--color-accent-glow)'
                        } : {}}
                        transition={{ type: "spring", stiffness: 300, damping: 20 }}
                    >
                        <input
                            ref={fileInputRef}
                            type="file"
                            multiple
                            accept=".pdf,.docx,.doc,.pptx,.ppt,.xlsx,.xls,.csv,.txt,.md"
                            style={{ display: 'none' }}
                            onChange={(e) => handleFileUpload(e.target.files)}
                        />

                        <AnimatePresence mode="wait">
                            {isUploading ? (
                                <motion.div
                                    key="uploading"
                                    initial={{ opacity: 0, scale: 0.8 }}
                                    animate={{ opacity: 1, scale: 1 }}
                                    exit={{ opacity: 0, scale: 0.8 }}
                                    className="upload-loading"
                                >
                                    <UploadSpinner />
                                    <motion.p
                                        initial={{ opacity: 0 }}
                                        animate={{ opacity: 1 }}
                                        transition={{ delay: 0.2 }}
                                        style={{ marginTop: '1rem', color: 'var(--color-accent)' }}
                                    >
                                        Uploading...
                                    </motion.p>
                                </motion.div>
                            ) : (
                                <motion.div
                                    key="idle"
                                    initial={{ opacity: 0 }}
                                    animate={{ opacity: 1 }}
                                    exit={{ opacity: 0 }}
                                >
                                    <motion.div
                                        animate={{ y: [0, -5, 0] }}
                                        transition={{ duration: 2, repeat: Infinity, ease: "easeInOut" }}
                                    >
                                        <Upload className="upload-zone-icon" />
                                    </motion.div>
                                    <p className="upload-zone-text">
                                        <strong>Click to upload</strong> or drag and drop
                                        <br />
                                        PDF, DOCX, PPTX, XLSX, CSV, TXT, MD
                                    </p>
                                </motion.div>
                            )}
                        </AnimatePresence>
                    </motion.div>
                </section>

                {/* Document List */}
                <div className="document-list">
                    <h3 className="document-list-title">
                        Documents ({documents.length})
                    </h3>

                    <AnimatePresence mode="popLayout">
                        {documents.length === 0 ? (
                            <motion.div
                                className="empty-state"
                                style={{ padding: '2rem 1rem' }}
                                {...fadeInUp}
                            >
                                <FileText style={{ width: 40, height: 40, opacity: 0.3 }} />
                                <p style={{ marginTop: '0.5rem', fontSize: '0.875rem' }}>
                                    No documents yet
                                </p>
                            </motion.div>
                        ) : (
                            <motion.div variants={staggerContainer} initial="initial" animate="animate">
                                {documents.map((doc: Document, index: number) => (
                                    <motion.div
                                        key={doc.id}
                                        className="document-item"
                                        variants={fadeInUp}
                                        initial="initial"
                                        animate="animate"
                                        exit="exit"
                                        layout
                                        transition={{
                                            type: "spring",
                                            stiffness: 500,
                                            damping: 30,
                                            delay: index * 0.05
                                        }}
                                        whileHover={{
                                            backgroundColor: 'var(--color-surface-hover)',
                                            x: 4
                                        }}
                                    >
                                        <motion.span
                                            className="document-icon"
                                            animate={doc.status === 'processing' ? {
                                                rotate: [0, 10, -10, 0],
                                                transition: { duration: 0.5, repeat: Infinity }
                                            } : {}}
                                        >
                                            {getFileIcon(doc.file_type)}
                                        </motion.span>
                                        <div className="document-info">
                                            <div className="document-name" title={doc.filename}>
                                                {doc.filename}
                                            </div>
                                            <div className="document-meta">
                                                <span>{formatFileSize(doc.file_size)}</span>
                                                <motion.span
                                                    className={cn('status-badge', `status-${doc.status}`)}
                                                    initial={{ scale: 0.8 }}
                                                    animate={{ scale: 1 }}
                                                    transition={{ type: "spring" }}
                                                >
                                                    {doc.status === 'processing' && (
                                                        <motion.span
                                                            animate={{ rotate: 360 }}
                                                            transition={{ duration: 1, repeat: Infinity, ease: "linear" }}
                                                            style={{ display: 'inline-block', marginRight: 4 }}
                                                        >
                                                            <RefreshCw style={{ width: 10, height: 10 }} />
                                                        </motion.span>
                                                    )}
                                                    {doc.status}
                                                </motion.span>
                                            </div>
                                        </div>
                                        <motion.button
                                            className="btn btn-ghost btn-icon"
                                            onClick={(e: React.MouseEvent) => {
                                                e.stopPropagation();
                                                handleDeleteDocument(doc.id);
                                            }}
                                            title="Delete document"
                                            whileHover={{ scale: 1.1, color: 'var(--color-error)' }}
                                            whileTap={{ scale: 0.9 }}
                                        >
                                            <Trash2 style={{ width: 16, height: 16 }} />
                                        </motion.button>
                                    </motion.div>
                                ))}
                            </motion.div>
                        )}
                    </AnimatePresence>
                </div>
            </motion.aside>

            {/* Main Content */}
            <main className="main-content">
                {/* Header */}
                <motion.header
                    className="header"
                    initial={{ y: -60, opacity: 0 }}
                    animate={{ y: 0, opacity: 1 }}
                    transition={{ type: "spring", stiffness: 100, damping: 20 }}
                >
                    <motion.h1
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        transition={{ delay: 0.2 }}
                    >
                        Document Chatbot
                    </motion.h1>
                    <motion.p
                        style={{ color: 'var(--color-text-muted)', fontSize: '0.875rem', marginTop: '4px' }}
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        transition={{ delay: 0.3 }}
                    >
                        {readyDocCount > 0
                            ? `${readyDocCount} document${readyDocCount > 1 ? 's' : ''} ready for chat`
                            : 'Upload documents to start chatting'}
                    </motion.p>
                </motion.header>

                {/* Chat Container */}
                <div className="chat-container">
                    {/* Messages */}
                    <div className="chat-messages">
                        <AnimatePresence mode="popLayout">
                            {messages.length === 0 ? (
                                <motion.div
                                    className="empty-state"
                                    key="empty"
                                    initial={{ opacity: 0, scale: 0.9 }}
                                    animate={{ opacity: 1, scale: 1 }}
                                    exit={{ opacity: 0, scale: 0.9 }}
                                    transition={{ type: "spring", stiffness: 100 }}
                                >
                                    <motion.div
                                        animate={{
                                            y: [0, -10, 0],
                                            rotate: [0, 5, -5, 0]
                                        }}
                                        transition={{
                                            duration: 4,
                                            repeat: Infinity,
                                            ease: "easeInOut"
                                        }}
                                    >
                                        <MessageSquare className="empty-state-icon" />
                                    </motion.div>
                                    <h2 className="empty-state-title">Start a conversation</h2>
                                    <p className="empty-state-text">
                                        Upload documents and ask questions. The AI will answer based on
                                        the content of your documents.
                                    </p>
                                </motion.div>
                            ) : (
                                messages.map((message: DisplayMessage, index: number) => (
                                    <motion.div
                                        key={message.id}
                                        className={cn('message', `message-${message.role}`)}
                                        variants={message.role === 'user' ? slideInRight : slideInLeft}
                                        initial="initial"
                                        animate="animate"
                                        exit="exit"
                                        layout
                                        transition={{
                                            type: "spring",
                                            stiffness: 500,
                                            damping: 40,
                                            delay: index === messages.length - 1 ? 0 : 0
                                        }}
                                    >
                                        <motion.div
                                            className="message-avatar"
                                            initial={{ scale: 0 }}
                                            animate={{ scale: 1 }}
                                            transition={{
                                                type: "spring",
                                                stiffness: 500,
                                                damping: 30,
                                                delay: 0.1
                                            }}
                                        >
                                            {message.role === 'user' ? '👤' : (
                                                <motion.span
                                                    animate={message.isStreaming ? {
                                                        rotate: [0, 10, -10, 0],
                                                        scale: [1, 1.1, 1]
                                                    } : {}}
                                                    transition={{
                                                        duration: 1,
                                                        repeat: message.isStreaming ? Infinity : 0
                                                    }}
                                                >
                                                    🤖
                                                </motion.span>
                                            )}
                                        </motion.div>
                                        <motion.div
                                            className="message-content"
                                            initial={{ opacity: 0, x: message.role === 'user' ? 20 : -20 }}
                                            animate={{ opacity: 1, x: 0 }}
                                            transition={{ delay: 0.15 }}
                                        >
                                            <div className="message-text">
                                                <ReactMarkdown remarkPlugins={[remarkGfm]}>
                                                    {message.content}
                                                </ReactMarkdown>
                                                {message.isStreaming && message.content && <StreamingCursor />}
                                                {message.isStreaming && !message.content && (
                                                    <motion.span
                                                        className="thinking-indicator"
                                                        initial={{ opacity: 0 }}
                                                        animate={{ opacity: 1 }}
                                                    >
                                                        <Sparkles size={16} style={{ marginRight: 8, color: 'var(--color-accent)' }} />
                                                        Thinking
                                                        <LoadingDots />
                                                    </motion.span>
                                                )}
                                            </div>
                                        </motion.div>
                                    </motion.div>
                                ))
                            )}
                        </AnimatePresence>
                        <div ref={messagesEndRef} />
                    </div>

                    {/* Input */}
                    <motion.div
                        className="chat-input-container"
                        initial={{ y: 60, opacity: 0 }}
                        animate={{ y: 0, opacity: 1 }}
                        transition={{ type: "spring", stiffness: 100, damping: 20, delay: 0.3 }}
                    >
                        <div className="chat-input-wrapper">
                            <motion.textarea
                                ref={textareaRef}
                                className="chat-input"
                                value={inputValue}
                                onChange={(e: React.ChangeEvent<HTMLTextAreaElement>) => setInputValue(e.target.value)}
                                onKeyDown={handleKeyPress}
                                placeholder={
                                    readyDocCount > 0
                                        ? 'Ask a question about your documents...'
                                        : 'Upload documents first to start chatting...'
                                }
                                disabled={readyDocCount === 0 || isLoading}
                                rows={1}
                                whileFocus={{
                                    boxShadow: 'none',
                                    borderColor: 'transparent'
                                }}
                            />
                            <motion.button
                                className="send-button"
                                onClick={handleSendMessage}
                                disabled={!inputValue.trim() || readyDocCount === 0 || isLoading}
                                whileHover={{ scale: 1.05 }}
                                whileTap={{ scale: 0.95 }}
                                animate={isLoading ? {
                                    rotate: [0, 360],
                                    transition: { duration: 1, repeat: Infinity, ease: "linear" }
                                } : {}}
                            >
                                {isLoading ? (
                                    <RefreshCw style={{ width: 20, height: 20 }} />
                                ) : (
                                    <Send style={{ width: 20, height: 20 }} />
                                )}
                            </motion.button>
                        </div>
                    </motion.div>
                </div>
            </main>
        </div>
    );
}
