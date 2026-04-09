from fastapi import APIRouter, Query
from vectorstore import semantic_search, get_collection

router = APIRouter()


def _top_rated(books: list, n: int = 12) -> list:
    def rating(b):
        try: return float(b.get("average_rating", 0))
        except: return 0.0
    return sorted(books, key=rating, reverse=True)[:n]


# ── Expose _score as a no-op shim so chat.py import doesn't break ─────────────
def _score(book, terms, phrases):
    """Legacy shim — semantic search replaces keyword scoring."""
    return 0.0


@router.get("/search")
def search(q: str = Query(..., min_length=1), limit: int = 10):
    """Semantic search across title, author, description."""
    return semantic_search(q, n=limit)


@router.get("/category/{name}")
def by_category(name: str, limit: int = 12):
    """Return semantically relevant books for a given category/genre."""
    return semantic_search(f"{name} books", n=limit)


@router.get("/similar")
def similar(titles: str = Query(...), limit: int = 8):
    """Return books similar to a comma-separated list of seed titles."""
    return semantic_search(titles, n=limit)


@router.get("/recommend")
def recommend(keywords: str = Query(None), query: str = Query(None), limit: int = 8):
    """
    Semantic recommendation. Accepts ?query= (natural language) or
    ?keywords= (legacy) for backwards compatibility.
    """
    q = query or keywords or ""
    return semantic_search(q, n=limit)
