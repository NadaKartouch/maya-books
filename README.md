# Maya Books

An agentic book recommendation system with a cozy vintage bookshop experience.

## Setup

1. Download `books.csv` from the [Kaggle dataset](https://www.kaggle.com/datasets/mihikaajayjadhav/books-dataset-15k-books-across-100-categories) and place it in this project folder.
   - The file should be named `books.csv` (rename if needed)
   - Expected columns: `Title`, `Author`, `Genre`, `Sub-Genre`, `Description`, `Rating`, `No. of ratings`, `URL`
2. Serve the project with any local HTTP server (required for CSV loading):

```bash
# Python
python -m http.server 8080

# Node
npx serve .
```

3. Open `http://localhost:8080` in your browser.

> Without `books.csv`, the app falls back to a small sample dataset so you can still explore the UI.

## Features

- **Chat with the Bookseller** — Conversational recommendations via Margaret, your virtual bookseller
- **Books I've Loved** — Search your favorites and get similar recommendations  
- **Browse by Mood** — Pick a genre/category and browse top-rated books

## Adding LLM Support

In `chat.js`, replace the `getReply()` function with a call to your preferred LLM API (OpenAI, Anthropic, etc.) when you're ready to upgrade from the rule-based engine.
