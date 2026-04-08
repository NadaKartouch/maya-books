# Maya Books

An agentic book recommendation system with a cozy vintage bookshop experience.
Powered by a local Ollama LLM (tool-calling agent) and ChromaDB semantic search.

## Project Structure

```
maya-books/
├── frontend/           # Static HTML/CSS/JS app
│   ├── index.html
│   ├── style.css
│   ├── app.js
│   ├── api.js
│   ├── chat.js
│   ├── favorites.js
│   ├── categories.js
│   └── books.csv       ← place Kaggle CSV here (frontend) AND in backend/
└── backend/
    ├── main.py
    ├── vectorstore.py  # ChromaDB + Ollama embeddings
    ├── ingest.py       # One-time CSV → vector DB ingestion script
    ├── requirements.txt
    ├── chroma_db/      # Auto-created after ingest
    └── routers/
        ├── books.py    # /books/search, /category, /similar, /recommend
        └── chat.py     # /chat/message (Ollama agent loop)
```

## Prerequisites

- Python 3.10+
- [Ollama](https://ollama.com) installed and running

Pull the required models:

```bash
ollama pull llama3.2          # chat agent (tool-calling)
ollama pull nomic-embed-text  # embeddings for semantic search
```

## Backend Setup

```bash
cd backend
pip install -r requirements.txt
```

Copy `books.csv` into `backend/` (same file as the one in `frontend/`), then run the
one-time ingestion to build the vector database:

```bash
python ingest.py
```

This embeds every book's title, genre, and description into ChromaDB. Only needs to
run once — or again if you update the CSV.

Start the API server:

```bash
uvicorn main:app --reload --port 8000
```

API docs: `http://localhost:8000/docs`

## Frontend Setup

Download `books.csv` from the [Kaggle dataset](https://www.kaggle.com/datasets/mihikaajayjadhav/books-dataset-15k-books-across-100-categories)
and place it in `frontend/`. Then serve with any static HTTP server:

```bash
cd frontend
python -m http.server 8080
# or
npx serve .
```

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/books/search?q=...` | Semantic search by query |
| GET | `/books/category/{name}` | Books by genre |
| GET | `/books/similar?titles=...` | Similar books by title |
| GET | `/books/recommend?keywords=...` | Semantic recommendations (used by chat) |
| POST | `/chat/message` | Agentic chat turn → reply + books |

## Changing the Chat Model

Edit `OLLAMA_MODEL` at the top of `backend/routers/chat.py`. Any Ollama model with
tool-calling support works — `llama3.2`, `llama3.1`, `mistral`, `qwen2.5`.
