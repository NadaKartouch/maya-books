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

CSV_PATH = pathlib.Path(__file__).parent / "books.csv"
BATCH    = 50   # embed N books at a time to avoid memory spikes


def _load_csv() -> list[dict]:
    if not CSV_PATH.exists():
        print(f"ERROR: {CSV_PATH} not found. Copy books.csv into backend/")
        sys.exit(1)
    books = []
    with open(CSV_PATH, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            title   = row.get("Title")  or row.get("title",   "")
            authors = row.get("Author") or row.get("authors", "")
            if not title or not authors:
                continue
            books.append({
                "title":          title,
                "authors":        authors,
                "categories":     row.get("Genre")          or row.get("categories",     ""),
                "sub_genre":      row.get("Sub-Genre",       ""),
                "description":    row.get("Description")    or row.get("description",    ""),
                "average_rating": row.get("Rating")         or row.get("average_rating", ""),
                "num_ratings":    row.get("No. of ratings") or row.get("ratings_count",  ""),
                "thumbnail":      row.get("URL")            or row.get("thumbnail",      ""),
            })
    return books


def _make_document(book: dict) -> str:
    """Text fed to the embedding model — richer = better retrieval."""
    return (
        f"{book['title']} by {book['authors']}. "
        f"Genre: {book['categories']} {book['sub_genre']}. "
        f"{book['description']}"
    ).strip()


def ingest():
    books = _load_csv()
    print(f"Loaded {len(books)} books from CSV")

    col = get_collection()

    # Skip books already ingested (safe to re-run)
    existing = set(col.get()["ids"]) if col.count() > 0 else set()
    new_books = [b for i, b in enumerate(books) if str(i) not in existing]

    if not new_books:
        print("All books already ingested. Nothing to do.")
        return

    print(f"Embedding {len(new_books)} new books using '{EMBED_MODEL}'...")
    print("(This may take a few minutes on first run)\n")

    for start in range(0, len(new_books), BATCH):
        batch = new_books[start : start + BATCH]
        ids   = [str(books.index(b)) for b in batch]
        docs  = [_make_document(b) for b in batch]
        # Store all fields as metadata so we can return them without re-loading CSV
        metas = [{k: (v or "") for k, v in b.items()} for b in batch]

        col.add(ids=ids, documents=docs, metadatas=metas)
        print(f"  Ingested {min(start + BATCH, len(new_books))}/{len(new_books)}", end="\r")

    print(f"\nDone. Collection now has {col.count()} books.")


if __name__ == "__main__":
    ingest()
