# KnowledgeVault 🧠

**Local-first RAG (Retrieval-Augmented Generation) Knowledge Base**

A privacy-focused personal knowledge management system with semantic search powered by vector embeddings. Store, search, and chat with your documents—all running locally.

## Features

- 📄 **Document Ingestion** - Support for PDF, Markdown, TXT, and plain text
- 🔍 **Semantic Search** - Vector-based similarity search using embeddings
- 💬 **Chat Interface** - Ask questions about your documents with RAG
- 🏠 **100% Local** - All data and processing stays on your machine
- 🔒 **Privacy First** - No cloud uploads, no subscriptions
- ⚡ **Fast** - ChromaDB for efficient vector storage and retrieval
- 🎨 **Modern UI** - Clean React interface (coming soon)

## Tech Stack

### Backend
- **FastAPI** - Modern Python web framework
- **ChromaDB** - Vector database for embeddings
- **LangChain** - RAG orchestration
- **Sentence Transformers** - Local embeddings (all-MiniLM-L6-v2)
- **PyPDF2** - PDF parsing
- **python-multipart** - File upload support

### Frontend (Planned)
- **React** - UI framework
- **Vite** - Build tool
- **TailwindCSS** - Styling
- **React Query** - Data fetching

## Architecture

```
┌─────────────┐
│   React UI  │
└──────┬──────┘
       │ HTTP/REST
┌──────▼──────┐
│  FastAPI    │
│   Server    │
└──────┬──────┘
       │
   ┌───┴────┐
   │        │
┌──▼──┐  ┌─▼────────┐
│Chroma│  │Embeddings│
│  DB  │  │  Model   │
└──────┘  └──────────┘
```

## Quick Start

### Prerequisites
- Python 3.9+
- pip or uv

### Installation

```bash
# Clone the repository
git clone https://github.com/NoyaUber/KnowledgeVault.git
cd KnowledgeVault

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run the server
python -m uvicorn app.main:app --reload
```

Server runs at: `http://localhost:8000`

API docs: `http://localhost:8000/docs`

### Usage

#### 1. Upload Documents
```bash
curl -X POST "http://localhost:8000/api/documents/upload" \
  -F "file=@document.pdf" \
  -F "title=My Document"
```

#### 2. Search Documents
```bash
curl -X POST "http://localhost:8000/api/search" \
  -H "Content-Type: application/json" \
  -d '{"query": "What is RAG?", "limit": 5}'
```

#### 3. Chat (RAG Query)
```bash
curl -X POST "http://localhost:8000/api/chat" \
  -H "Content-Type: application/json" \
  -d '{"question": "Explain the main concepts from the uploaded documents"}'
```

## Project Structure

```
KnowledgeVault/
├── app/
│   ├── main.py              # FastAPI app entry point
│   ├── api/
│   │   ├── documents.py     # Document upload/management endpoints
│   │   ├── search.py        # Semantic search endpoints
│   │   └── chat.py          # RAG chat endpoints
│   ├── core/
│   │   ├── config.py        # Configuration
│   │   ├── embeddings.py    # Embedding generation
│   │   └── vector_store.py  # ChromaDB wrapper
│   ├── services/
│   │   ├── document_processor.py  # PDF/text parsing
│   │   ├── chunker.py              # Text chunking logic
│   │   └── rag_engine.py           # RAG query logic
│   └── models/
│       └── schemas.py       # Pydantic models
├── data/
│   ├── uploads/             # Uploaded files
│   └── chromadb/            # Vector database storage
├── frontend/                # React app (coming soon)
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## Configuration

Create a `.env` file:

```env
# Server
HOST=0.0.0.0
PORT=8000

# ChromaDB
CHROMA_PERSIST_DIR=./data/chromadb

# Embeddings
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
CHUNK_SIZE=500
CHUNK_OVERLAP=50

# Optional: OpenAI API for chat completion (or use local LLM)
# OPENAI_API_KEY=sk-...
```

## Roadmap

- [x] FastAPI backend setup
- [x] ChromaDB integration
- [x] Document upload (PDF, TXT, Markdown)
- [x] Text chunking and embedding
- [x] Semantic search API
- [x] RAG chat endpoint
- [x] React frontend
- [x] Browser extension for web capture
- [x] Notion import
- [x] Markdown preview
- [x] Collections/folders
- [x] Tags and metadata
- [x] Export functionality
- [x] Local LLM integration (Ollama)
- [ ] Multi-user support

## Development

```bash
# Install dev dependencies
pip install -r requirements-dev.txt

# Run tests
pytest

# Format code
black app/
isort app/

# Type checking
mypy app/
```

## Contributing

Contributions welcome! Please open an issue or PR.

## License

MIT License - see LICENSE file for details.

## Credits

Built with ❤️ by [Noya](https://github.com/NoyaUber)

Inspired by the growing need for privacy-focused, local-first knowledge management tools.
