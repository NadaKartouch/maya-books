# Maya Books

An agentic book recommendation system with a cozy vintage bookshop experience.

## Project Structure

```
maya-books/
├── frontend/       # Static HTML/CSS/JS app
│   ├── index.html
│   ├── style.css
│   ├── app.js
│   ├── api.js
│   ├── chat.js
│   ├── favorites.js
│   ├── categories.js
│   └── books.csv   ← place Kaggle CSV here
└── backend/        # FastAPI Python backend
    ├── main.py
    ├── data.py
    ├── requirements.txt
    └── routers/
        ├── books.py   # /books/search, /category, /similar, /recommend
        └── chat.py    # /chat/message
```

## Frontend Setup

1. Download `books.csv` from the [Kaggle dataset](https://www.kaggle.com/datasets/mihikaajayjadhav/books-dataset-15k-books-across-100-categories) and place it in `frontend/`.
2. Serve with any local HTTP server:

```bash
cd frontend
python -m http.server 8080
# or
npx serve .
```

## Backend Setup

```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

API docs available at `http://localhost:8000/docs`

### Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/books/search?q=...` | Full-text search |
| GET | `/books/category/{name}` | Books by genre |
| GET | `/books/similar?titles=...` | Similar books |
| GET | `/books/recommend?keywords=...` | Keyword recommendations (chat) |
| POST | `/chat/message` | Chat turn → reply + keywords |

## Adding LLM Support

In `backend/routers/chat.py`, replace the `rule_based_reply()` call inside the `chat_message` endpoint with your LLM API call (OpenAI, Anthropic, etc.).
