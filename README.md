# Document Chatbot

A production-grade document intelligence chatbot with SSE streaming, RAG-based retrieval, and multi-format document support.

## Features

- 📄 Multi-format document support (PDF, DOCX, PPTX, XLSX, CSV, TXT, Markdown)
- 💬 Real-time chat with SSE streaming
- 🔍 RAG-based retrieval for grounded answers
- 🎯 Answers strictly from uploaded documents
- 📚 Conversation history

## Tech Stack

- **Frontend**: Next.js 15, TypeScript, React
- **Backend**: FastAPI, Python 3.11+
- **AI**: Google Gemini
- **Databases**: MongoDB, ChromaDB
- **Streaming**: Server-Sent Events (SSE)

## Quick Start

### Prerequisites

- Python 3.11+
- Node.js 18+
- MongoDB
- Google Gemini API Key

### Backend Setup

```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env with your API keys
uvicorn app.main:app --reload
```

### Frontend Setup

```bash
cd frontend
npm install
cp .env.example .env.local
# Edit .env.local with your settings
npm run dev
```

### Docker Setup

```bash
docker-compose up --build
```

## Environment Variables

### Backend (.env)
```
GEMINI_API_KEY=your_gemini_api_key
MONGODB_URI=mongodb://localhost:27017
MONGODB_DB_NAME=document_chatbot
CHROMA_PERSIST_DIR=./chroma_data
```

### Frontend (.env.local)
```
NEXT_PUBLIC_API_URL=http://localhost:8000
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | /api/upload | Upload documents |
| GET | /api/documents | List documents |
| DELETE | /api/documents/{id} | Delete document |
| POST | /api/chat | Chat with SSE streaming |
| GET | /api/conversations | List conversations |

## Architecture

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│   Next.js UI    │────▶│   FastAPI       │────▶│   Gemini API    │
│   (SSE Client)  │◀────│   (SSE Server)  │◀────│   (Streaming)   │
└─────────────────┘     └────────┬────────┘     └─────────────────┘
                                 │
                    ┌────────────┴────────────┐
                    ▼                         ▼
           ┌─────────────────┐       ┌─────────────────┐
           │    MongoDB      │       │    ChromaDB     │
           │   (Metadata)    │       │   (Vectors)     │
           └─────────────────┘       └─────────────────┘
```

## License

MIT
