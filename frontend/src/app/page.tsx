"use client";

import { useState, useEffect, useRef, FormEvent, ChangeEvent } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { useRouter } from "next/navigation";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import {
    Send,
    Mic,
    MicOff,
    Paperclip,
    Plus,
    MessageSquare,
    LogOut,
    Sparkles,
    FileText,
    Loader2,
    ChevronLeft,
    ChevronRight,
    X,
    Upload,
    Trash2,
} from "lucide-react";
import {
    BarChart,
    Bar,
    LineChart,
    Line,
    PieChart,
    Pie,
    AreaChart,
    Area,
    XAxis,
    YAxis,
    CartesianGrid,
    Tooltip,
    Legend,
    ResponsiveContainer,
    Cell,
} from "recharts";

// Types
interface Message {
    id: string;
    role: "user" | "assistant";
    content: string;
    visualization?: ChartData;
}

interface ChatSession {
    id: string;
    title: string;
    created_at: string;
}

interface ChartData {
    title: string;
    type: "bar" | "line" | "pie" | "area";
    labels: string[];
    datasets: { label: string; data: number[] }[];
    description: string;
}

// Chart Colors
const CHART_COLORS = [
    "#818cf8",
    "#a78bfa",
    "#c084fc",
    "#e879f9",
    "#f472b6",
    "#fb7185",
];

// Visualization Component
function VisualizationChart({ data }: { data: ChartData }) {
    const chartData = data.labels.map((label, i) => ({
        name: label,
        ...data.datasets.reduce(
            (acc, ds) => ({ ...acc, [ds.label]: ds.data[i] }),
            {}
        ),
    }));

    const renderChart = () => {
        switch (data.type) {
            case "bar":
                return (
                    <BarChart data={chartData}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#27272a" />
                        <XAxis dataKey="name" stroke="#71717a" fontSize={12} />
                        <YAxis stroke="#71717a" fontSize={12} />
                        <Tooltip
                            contentStyle={{
                                backgroundColor: "#18181b",
                                border: "1px solid #27272a",
                                borderRadius: "8px",
                            }}
                        />
                        <Legend />
                        {data.datasets.map((ds, i) => (
                            <Bar
                                key={ds.label}
                                dataKey={ds.label}
                                fill={CHART_COLORS[i % CHART_COLORS.length]}
                                radius={[4, 4, 0, 0]}
                            />
                        ))}
                    </BarChart>
                );
            case "line":
                return (
                    <LineChart data={chartData}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#27272a" />
                        <XAxis dataKey="name" stroke="#71717a" fontSize={12} />
                        <YAxis stroke="#71717a" fontSize={12} />
                        <Tooltip
                            contentStyle={{
                                backgroundColor: "#18181b",
                                border: "1px solid #27272a",
                                borderRadius: "8px",
                            }}
                        />
                        <Legend />
                        {data.datasets.map((ds, i) => (
                            <Line
                                key={ds.label}
                                type="monotone"
                                dataKey={ds.label}
                                stroke={CHART_COLORS[i % CHART_COLORS.length]}
                                strokeWidth={2}
                                dot={{ fill: CHART_COLORS[i % CHART_COLORS.length] }}
                            />
                        ))}
                    </LineChart>
                );
            case "pie":
                const pieData = data.labels.map((label, i) => ({
                    name: label,
                    value: data.datasets[0]?.data[i] || 0,
                }));
                return (
                    <PieChart>
                        <Pie
                            data={pieData}
                            cx="50%"
                            cy="50%"
                            outerRadius={80}
                            dataKey="value"
                            label
                        >
                            {pieData.map((_, i) => (
                                <Cell
                                    key={`cell-${i}`}
                                    fill={CHART_COLORS[i % CHART_COLORS.length]}
                                />
                            ))}
                        </Pie>
                        <Tooltip
                            contentStyle={{
                                backgroundColor: "#18181b",
                                border: "1px solid #27272a",
                                borderRadius: "8px",
                            }}
                        />
                        <Legend />
                    </PieChart>
                );
            case "area":
                return (
                    <AreaChart data={chartData}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#27272a" />
                        <XAxis dataKey="name" stroke="#71717a" fontSize={12} />
                        <YAxis stroke="#71717a" fontSize={12} />
                        <Tooltip
                            contentStyle={{
                                backgroundColor: "#18181b",
                                border: "1px solid #27272a",
                                borderRadius: "8px",
                            }}
                        />
                        <Legend />
                        {data.datasets.map((ds, i) => (
                            <Area
                                key={ds.label}
                                type="monotone"
                                dataKey={ds.label}
                                stroke={CHART_COLORS[i % CHART_COLORS.length]}
                                fill={CHART_COLORS[i % CHART_COLORS.length]}
                                fillOpacity={0.3}
                            />
                        ))}
                    </AreaChart>
                );
            default:
                return null;
        }
    };

    return (
        <motion.div
            initial={{ opacity: 0, scale: 0.95 }}
            animate={{ opacity: 1, scale: 1 }}
            className="mt-4 p-4 bg-zinc-900/50 border border-zinc-800 rounded-xl"
        >
            <h4 className="text-sm font-medium text-zinc-300 mb-3">{data.title}</h4>
            <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                    {renderChart()}
                </ResponsiveContainer>
            </div>
            <p className="text-xs text-zinc-500 mt-3">{data.description}</p>
        </motion.div>
    );
}

// Main Chat Component
export default function ChatPage() {
    const router = useRouter();
    const [messages, setMessages] = useState<Message[]>([]);
    const [input, setInput] = useState("");
    const [isLoading, setIsLoading] = useState(false);
    const [sessions, setSessions] = useState<ChatSession[]>([]);
    const [currentSession, setCurrentSession] = useState<string | null>(null);
    const [sidebarOpen, setSidebarOpen] = useState(true);
    const [isRecording, setIsRecording] = useState(false);
    const [uploadedFiles, setUploadedFiles] = useState<File[]>([]);
    const [isUploading, setIsUploading] = useState(false);
    const [documents, setDocuments] = useState<{ id: string; filename: string }[]>([]);

    const messagesEndRef = useRef<HTMLDivElement>(null);
    const fileInputRef = useRef<HTMLInputElement>(null);
    const mediaRecorderRef = useRef<MediaRecorder | null>(null);
    const audioChunksRef = useRef<Blob[]>([]);

    const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

    // Auth check
    useEffect(() => {
        const token = localStorage.getItem("token");
        if (!token) {
            router.push("/login");
        } else {
            fetchSessions();
            fetchDocuments();
        }
    }, [router]);

    // Scroll to bottom
    useEffect(() => {
        messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
    }, [messages]);

    const getAuthHeaders = () => ({
        Authorization: `Bearer ${localStorage.getItem("token")}`,
    });

    const fetchSessions = async () => {
        try {
            // Fetch all conversations for the user (removed session_id filter)
            const res = await fetch(`${API_URL}/conversations`, {
                headers: getAuthHeaders(),
            });
            if (res.ok) {
                const data = await res.json();
                setSessions(data.conversations || []);
            }
        } catch (error) {
            console.error("Failed to fetch sessions:", error);
        }
    };

    const fetchMessages = async (convId: string) => {
        if (!convId) return;
        setIsLoading(true);
        try {
            const res = await fetch(`${API_URL}/conversations/${convId}/messages`, {
                headers: getAuthHeaders(),
            });
            if (res.ok) {
                const data = await res.json();
                // Map backend messages to frontend format
                const loadedMessages = data.messages.map((msg: any) => ({
                    id: msg.id,
                    role: msg.role,
                    content: msg.content,
                    visualization: msg.visualization // Assuming backend stores/returns this?
                }));
                setMessages(loadedMessages);
            }
        } catch (error) {
            console.error("Failed to fetch messages:", error);
        } finally {
            setIsLoading(false);
        }
    };

    // Load messages when currentSession changes
    useEffect(() => {
        if (currentSession) {
            fetchMessages(currentSession);
        }
    }, [currentSession]);

    const fetchDocuments = async () => {
        try {
            const res = await fetch(`${API_URL}/documents?session_id=${currentSession || "default"}`, {
                headers: getAuthHeaders(),
            });
            if (res.ok) {
                const data = await res.json();
                setDocuments(data.documents || []);
            }
        } catch (error) {
            console.error("Failed to fetch documents:", error);
        }
    };

    const handleNewChat = () => {
        setMessages([]);
        setCurrentSession(null); // Clear active conversation
    };

    const handleLogout = () => {
        localStorage.removeItem("token");
        router.push("/login");
    };

    const handleFileSelect = (e: ChangeEvent<HTMLInputElement>) => {
        if (e.target.files) {
            setUploadedFiles(Array.from(e.target.files));
        }
    };

    const handleDeleteDocument = async (docId: string) => {
        try {
            const res = await fetch(`${API_URL}/documents/${docId}`, {
                method: "DELETE",
                headers: getAuthHeaders(),
            });
            if (res.ok) {
                fetchDocuments();
            }
        } catch (error) {
            console.error("Failed to delete document:", error);
        }
    };

    const handleUpload = async () => {
        if (uploadedFiles.length === 0) return;

        setIsUploading(true);

        try {
            // Upload each file individually (backend expects single file)
            for (const file of uploadedFiles) {
                const formData = new FormData();
                formData.append("file", file);
                formData.append("session_id", currentSession || "default");

                const res = await fetch(`${API_URL}/upload`, {
                    method: "POST",
                    headers: getAuthHeaders(),
                    body: formData,
                });

                if (!res.ok) {
                    console.error("Upload failed for:", file.name);
                }
            }
            setUploadedFiles([]);
            fetchDocuments();
        } catch (error) {
            console.error("Upload failed:", error);
        } finally {
            setIsUploading(false);
        }
    };

    const toggleRecording = async () => {
        if (isRecording) {
            mediaRecorderRef.current?.stop();
            setIsRecording(false);
        } else {
            try {
                const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
                const mediaRecorder = new MediaRecorder(stream);
                mediaRecorderRef.current = mediaRecorder;
                audioChunksRef.current = [];

                mediaRecorder.ondataavailable = (e) => {
                    audioChunksRef.current.push(e.data);
                };

                mediaRecorder.onstop = async () => {
                    const audioBlob = new Blob(audioChunksRef.current, { type: "audio/webm" });
                    stream.getTracks().forEach((track) => track.stop());
                    await sendAudioMessage(audioBlob);
                };

                mediaRecorder.start();
                setIsRecording(true);
            } catch (error) {
                console.error("Failed to start recording:", error);
            }
        }
    };

    const sendAudioMessage = async (audioBlob: Blob) => {
        setIsLoading(true);
        const formData = new FormData();
        formData.append("audio", audioBlob, "recording.webm");

        try {
            const res = await fetch(`${API_URL}/chat/audio`, {
                method: "POST",
                headers: getAuthHeaders(),
                body: formData,
            });

            if (res.ok) {
                const data = await res.json();
                setInput(data.transcription || "");
            }
        } catch (error) {
            console.error("Audio transcription failed:", error);
        } finally {
            setIsLoading(false);
        }
    };

    const handleSubmit = async (e: FormEvent) => {
        e.preventDefault();
        if (!input.trim() || isLoading) return;

        const userMessage: Message = {
            id: Date.now().toString(),
            role: "user",
            content: input.trim(),
        };

        setMessages((prev) => [...prev, userMessage]);
        setInput("");
        setIsLoading(true);

        try {
            const res = await fetch(`${API_URL}/chat`, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    ...getAuthHeaders(),
                },
                body: JSON.stringify({
                    question: userMessage.content,
                    conversation_id: currentSession, // Use the active conversation ID
                    // session_id is optional/redundant if conversation_id is present
                    document_ids: documents.map(d => d.id),
                }),
            });

            if (!res.ok) throw new Error("Chat failed");

            const reader = res.body?.getReader();
            const decoder = new TextDecoder();
            let assistantContent = "";
            let visualization: ChartData | undefined;

            const assistantMessage: Message = {
                id: (Date.now() + 1).toString(),
                role: "assistant",
                content: "",
            };

            setMessages((prev) => [...prev, assistantMessage]);

            while (reader) {
                const { done, value } = await reader.read();
                if (done) break;

                const chunk = decoder.decode(value);
                const lines = chunk.split("\n");

                for (const line of lines) {
                    if (line.startsWith("data: ")) {
                        try {
                            const data = JSON.parse(line.slice(6));
                            if (data.content) {
                                assistantContent += data.content;
                                setMessages((prev) =>
                                    prev.map((m) =>
                                        m.id === assistantMessage.id
                                            ? { ...m, content: assistantContent }
                                            : m
                                    )
                                );
                            }
                            if (data.visualization) {
                                visualization = data.visualization;
                                setMessages((prev) =>
                                    prev.map((m) =>
                                        m.id === assistantMessage.id
                                            ? { ...m, visualization }
                                            : m
                                    )
                                );
                            }
                            if (data.session_id) {
                                setCurrentSession(data.session_id);
                            }
                        } catch {
                            // Skip non-JSON lines
                        }
                    }
                }
            }

            fetchSessions();
        } catch (error) {
            console.error("Chat error:", error);
            setMessages((prev) => [
                ...prev,
                {
                    id: Date.now().toString(),
                    role: "assistant",
                    content: "Sorry, something went wrong. Please try again.",
                },
            ]);
        } finally {
            setIsLoading(false);
        }
    };

    return (
        <div className="h-screen bg-zinc-950 flex overflow-hidden">
            {/* Sidebar */}
            <AnimatePresence mode="wait">
                {sidebarOpen && (
                    <motion.aside
                        initial={{ width: 0, opacity: 0 }}
                        animate={{ width: 280, opacity: 1 }}
                        exit={{ width: 0, opacity: 0 }}
                        transition={{ duration: 0.2 }}
                        className="h-full bg-zinc-900/50 backdrop-blur-xl border-r border-zinc-800/50 flex flex-col overflow-hidden"
                    >
                        {/* Sidebar Header */}
                        <div className="p-4 border-b border-zinc-800/50">
                            <div className="flex items-center gap-3 mb-4">
                                <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-indigo-500 to-violet-600 flex items-center justify-center">
                                    <Sparkles className="w-4 h-4 text-white" />
                                </div>
                                <span className="font-semibold text-white">DocChat AI</span>
                            </div>
                            <button
                                onClick={handleNewChat}
                                className="w-full flex items-center gap-2 px-3 py-2.5 bg-zinc-800/50 hover:bg-zinc-800 border border-zinc-700/50 rounded-xl text-zinc-300 text-sm transition-colors"
                            >
                                <Plus className="w-4 h-4" />
                                New Chat
                            </button>
                        </div>

                        {/* Sessions */}
                        <div className="flex-1 overflow-y-auto p-3">
                            <p className="text-xs font-medium text-zinc-500 uppercase tracking-wider px-2 mb-2">
                                Recent Chats
                            </p>
                            {sessions.length === 0 ? (
                                <p className="text-zinc-600 text-sm px-2">No chats yet</p>
                            ) : (
                                sessions.map((session) => (
                                    <button
                                        key={session.id}
                                        onClick={() => setCurrentSession(session.id)}
                                        className={`w-full flex items-center gap-2 px-3 py-2 rounded-lg text-sm text-left transition-colors mb-1 ${currentSession === session.id
                                            ? "bg-zinc-800 text-white"
                                            : "text-zinc-400 hover:bg-zinc-800/50 hover:text-zinc-300"
                                            }`}
                                    >
                                        <MessageSquare className="w-4 h-4 flex-shrink-0" />
                                        <span className="truncate">{session.title || "Untitled"}</span>
                                    </button>
                                ))
                            )}
                        </div>

                        {/* Documents */}
                        <div className="p-3 border-t border-zinc-800/50">
                            <p className="text-xs font-medium text-zinc-500 uppercase tracking-wider px-2 mb-2">
                                Documents
                            </p>
                            {documents.slice(0, 5).map((doc) => (
                                <div
                                    key={doc.id}
                                    className="flex items-center justify-between gap-2 px-3 py-2 text-sm text-zinc-400 group"
                                >
                                    <div className="flex items-center gap-2 truncate">
                                        <FileText className="w-4 h-4" />
                                        <span className="truncate">{doc.filename}</span>
                                    </div>
                                    <button
                                        onClick={(e) => {
                                            e.stopPropagation();
                                            handleDeleteDocument(doc.id);
                                        }}
                                        className="opacity-0 group-hover:opacity-100 p-1 hover:text-red-400 transition-opacity"
                                        title="Delete Document"
                                    >
                                        <Trash2 className="w-3 h-3" />
                                    </button>
                                </div>
                            ))}
                        </div>

                        {/* Logout */}
                        <div className="p-3 border-t border-zinc-800/50">
                            <button
                                onClick={handleLogout}
                                className="w-full flex items-center gap-2 px-3 py-2 text-zinc-400 hover:text-white hover:bg-zinc-800/50 rounded-lg text-sm transition-colors"
                            >
                                <LogOut className="w-4 h-4" />
                                Sign Out
                            </button>
                        </div>
                    </motion.aside>
                )}
            </AnimatePresence>

            {/* Main Chat Area */}
            <main className="flex-1 flex flex-col overflow-hidden">
                {/* Toggle Sidebar */}
                <button
                    onClick={() => setSidebarOpen(!sidebarOpen)}
                    className="absolute top-4 left-4 z-10 p-2 bg-zinc-900/80 backdrop-blur border border-zinc-800 rounded-lg text-zinc-400 hover:text-white transition-colors"
                >
                    {sidebarOpen ? (
                        <ChevronLeft className="w-4 h-4" />
                    ) : (
                        <ChevronRight className="w-4 h-4" />
                    )}
                </button>

                {/* Messages */}
                <div className="flex-1 overflow-y-auto px-4 py-8">
                    <div className="max-w-3xl mx-auto space-y-6">
                        {messages.length === 0 ? (
                            <div className="h-full flex flex-col items-center justify-center text-center pt-32">
                                <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-indigo-500 to-violet-600 flex items-center justify-center mb-6 shadow-lg shadow-indigo-500/25">
                                    <Sparkles className="w-8 h-8 text-white" />
                                </div>
                                <h2 className="text-2xl font-semibold text-white mb-2">
                                    How can I help you today?
                                </h2>
                                <p className="text-zinc-500 max-w-md">
                                    Upload documents and ask questions, or just start a conversation.
                                </p>
                            </div>
                        ) : (
                            messages.map((message, index) => (
                                <motion.div
                                    key={message.id}
                                    initial={{ opacity: 0, y: 20 }}
                                    animate={{ opacity: 1, y: 0 }}
                                    transition={{ delay: index * 0.05 }}
                                    className={`flex gap-4 ${message.role === "user" ? "flex-row-reverse" : ""
                                        }`}
                                >
                                    <div
                                        className={`w-8 h-8 rounded-lg flex items-center justify-center flex-shrink-0 ${message.role === "user"
                                            ? "bg-gradient-to-br from-indigo-500 to-violet-600"
                                            : "bg-zinc-800 border border-zinc-700"
                                            }`}
                                    >
                                        {message.role === "user" ? (
                                            <span className="text-white text-sm font-medium">U</span>
                                        ) : (
                                            <Sparkles className="w-4 h-4 text-zinc-400" />
                                        )}
                                    </div>
                                    <div
                                        className={`max-w-[80%] ${message.role === "user"
                                            ? "bg-gradient-to-r from-indigo-500 to-violet-600 text-white rounded-2xl rounded-tr-md px-4 py-3"
                                            : "bg-zinc-900/50 border border-zinc-800 rounded-2xl rounded-tl-md px-4 py-3"
                                            }`}
                                    >
                                        <div className="prose prose-invert prose-sm max-w-none">
                                            <ReactMarkdown remarkPlugins={[remarkGfm]}>
                                                {message.content}
                                            </ReactMarkdown>
                                        </div>
                                        {message.visualization && (
                                            <VisualizationChart data={message.visualization} />
                                        )}
                                    </div>
                                </motion.div>
                            ))
                        )}
                        {isLoading && (
                            <motion.div
                                initial={{ opacity: 0 }}
                                animate={{ opacity: 1 }}
                                className="flex gap-4"
                            >
                                <div className="w-8 h-8 rounded-lg bg-zinc-800 border border-zinc-700 flex items-center justify-center">
                                    <Loader2 className="w-4 h-4 text-zinc-400 animate-spin" />
                                </div>
                                <div className="bg-zinc-900/50 border border-zinc-800 rounded-2xl rounded-tl-md px-4 py-3">
                                    <div className="flex gap-1">
                                        <span className="w-2 h-2 bg-zinc-600 rounded-full animate-bounce" />
                                        <span
                                            className="w-2 h-2 bg-zinc-600 rounded-full animate-bounce"
                                            style={{ animationDelay: "0.1s" }}
                                        />
                                        <span
                                            className="w-2 h-2 bg-zinc-600 rounded-full animate-bounce"
                                            style={{ animationDelay: "0.2s" }}
                                        />
                                    </div>
                                </div>
                            </motion.div>
                        )}
                        <div ref={messagesEndRef} />
                    </div>
                </div>

                {/* Input Area */}
                <div className="p-4 pb-6">
                    <div className="max-w-3xl mx-auto">
                        {/* File Upload Preview */}
                        {uploadedFiles.length > 0 && (
                            <motion.div
                                initial={{ opacity: 0, y: 10 }}
                                animate={{ opacity: 1, y: 0 }}
                                className="mb-3 flex flex-wrap gap-2"
                            >
                                {uploadedFiles.map((file, i) => (
                                    <div
                                        key={i}
                                        className="flex items-center gap-2 px-3 py-1.5 bg-zinc-800 border border-zinc-700 rounded-lg text-sm text-zinc-300"
                                    >
                                        <FileText className="w-3 h-3" />
                                        <span className="truncate max-w-32">{file.name}</span>
                                        <button
                                            onClick={() =>
                                                setUploadedFiles((prev) => prev.filter((_, idx) => idx !== i))
                                            }
                                            className="text-zinc-500 hover:text-white"
                                        >
                                            <X className="w-3 h-3" />
                                        </button>
                                    </div>
                                ))}
                                <button
                                    onClick={handleUpload}
                                    disabled={isUploading}
                                    className="flex items-center gap-2 px-3 py-1.5 bg-indigo-500/20 text-indigo-400 rounded-lg text-sm hover:bg-indigo-500/30 transition-colors"
                                >
                                    {isUploading ? (
                                        <Loader2 className="w-3 h-3 animate-spin" />
                                    ) : (
                                        <Upload className="w-3 h-3" />
                                    )}
                                    Upload
                                </button>
                            </motion.div>
                        )}

                        {/* Command Bar */}
                        <form onSubmit={handleSubmit} className="relative">
                            <div className="flex items-center gap-2 bg-zinc-900/80 backdrop-blur-xl border border-zinc-800 rounded-2xl p-2 shadow-lg shadow-black/20 focus-within:border-zinc-700 transition-colors">
                                {/* Attach Button */}
                                <button
                                    type="button"
                                    onClick={() => fileInputRef.current?.click()}
                                    className="p-2.5 text-zinc-500 hover:text-zinc-300 hover:bg-zinc-800 rounded-xl transition-colors"
                                >
                                    <Paperclip className="w-5 h-5" />
                                </button>
                                <input
                                    ref={fileInputRef}
                                    type="file"
                                    multiple
                                    accept=".pdf,.docx,.txt,.xlsx,.pptx"
                                    onChange={handleFileSelect}
                                    className="hidden"
                                />

                                {/* Input */}
                                <input
                                    type="text"
                                    value={input}
                                    onChange={(e) => setInput(e.target.value)}
                                    placeholder="Ask anything..."
                                    className="flex-1 bg-transparent border-none outline-none text-white placeholder-zinc-500 text-sm px-2"
                                />

                                {/* Mic Button */}
                                <button
                                    type="button"
                                    onClick={toggleRecording}
                                    className={`p-2.5 rounded-xl transition-colors ${isRecording
                                        ? "bg-red-500/20 text-red-400"
                                        : "text-zinc-500 hover:text-zinc-300 hover:bg-zinc-800"
                                        }`}
                                >
                                    {isRecording ? (
                                        <MicOff className="w-5 h-5" />
                                    ) : (
                                        <Mic className="w-5 h-5" />
                                    )}
                                </button>

                                {/* Send Button */}
                                <button
                                    type="submit"
                                    disabled={!input.trim() || isLoading}
                                    className="p-2.5 bg-gradient-to-r from-indigo-500 to-violet-600 text-white rounded-xl disabled:opacity-50 disabled:cursor-not-allowed hover:shadow-lg hover:shadow-indigo-500/25 transition-all"
                                >
                                    {isLoading ? (
                                        <Loader2 className="w-5 h-5 animate-spin" />
                                    ) : (
                                        <Send className="w-5 h-5" />
                                    )}
                                </button>
                            </div>
                        </form>

                        <p className="text-center text-xs text-zinc-600 mt-3">
                            AI can make mistakes. Verify important information.
                        </p>
                    </div>
                </div>
            </main>
        </div>
    );
}
