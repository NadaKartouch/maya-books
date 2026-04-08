"""
ingest.py — One-time script to embed books.csv into ChromaDB.

Run once (or re-run to refresh):
    python ingest.py

Requires Ollama running with nomic-embed-text pulled:
    ollama pull nomic-embed-text
"""
import csv
import pathlib
import sys
from vectorstore import get_collection, EMBED_MODEL

CSV_PATH  = pathlib.Path(__file__).parent / "books.csv"
BATCH     = 10    # small batches to stay within Ollama's request limits
MAX_CHARS = 800   # cap description length to avoid context overflow
MIN_DESC  = 50    # skip books with no real description — they embed as noise


def _load_csv() -> list[dict]:
    if not CSV_PATH.exists():
        print(f"ERROR: {CSV_PATH} not found. Copy books.csv into backend/")
        sys.exit(1)
    books = []
    with open(CSV_PATH, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            title   = row.get("Title")  or row.get("title",   "")
            authors = row.get("Author") or row.get("authors", "")
            desc    = row.get("Description") or row.get("description", "")
            if not title or not authors:
                continue
            # Skip books with no meaningful description — they embed poorly
            # and pollute search results with noise
            if len(desc.strip()) < MIN_DESC:
                continue
            books.append({
                "title":          title,
                "authors":        authors,
                "categories":     row.get("Genre")          or row.get("categories",     ""),
                "sub_genre":      row.get("Sub-Genre",       ""),
                "description":    desc,
                "average_rating": row.get("Rating")         or row.get("average_rating", ""),
                "num_ratings":    row.get("No. of ratings") or row.get("ratings_count",  ""),
                "thumbnail":      row.get("URL")            or row.get("thumbnail",      ""),
            })
    return books


def _make_document(book: dict) -> str:
    """
    Build the text fed to the embedding model.
    Put description first — it carries the most semantic signal.
    Title and genre come after so truncation doesn't cut the rich content.
    """
    desc = book["description"][:MAX_CHARS]
    genre = " ".join(filter(None, [book["categories"], book["sub_genre"]]))
    return f"{desc} Genre: {genre}. Title: {book['title']} by {book['authors']}.".strip()


def ingest():
    books = _load_csv()
    print(f"Loaded {len(books)} books with descriptions from CSV")

    col = get_collection()

    indexed   = list(enumerate(books))
    existing  = set(col.get()["ids"]) if col.count() > 0 else set()
    new_books = [(i, b) for i, b in indexed if str(i) not in existing]

    if not new_books:
        print("All books already ingested. Nothing to do.")
        return

    print(f"Embedding {len(new_books)} books using '{EMBED_MODEL}'...")
    print("(This may take a few minutes)\n")

    for start in range(0, len(new_books), BATCH):
        batch = new_books[start : start + BATCH]
        ids   = [str(i) for i, _ in batch]
        docs  = [_make_document(b) for _, b in batch]
        metas = [{k: (v or "") for k, v in b.items()} for _, b in batch]

        col.add(ids=ids, documents=docs, metadatas=metas)
        print(f"  Ingested {min(start + BATCH, len(new_books))}/{len(new_books)}", end="\r")

    print(f"\nDone. Collection now has {col.count()} books.")


if __name__ == "__main__":
    ingest()
