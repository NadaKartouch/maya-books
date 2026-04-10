from fastapi import APIRouter, Query
from pydantic import BaseModel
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


class CompareRequest(BaseModel):
    book1: dict
    book2: dict

def _format_comparison(b1: dict, b2: dict) -> str:
    """Generate a warm, structured comparison without any LLM call."""
    def rating_label(b):
        try:
            r = float(b.get("average_rating", 0))
            if r >= 4.3: return "very highly rated"
            if r >= 4.0: return "highly rated"
            if r >= 3.5: return "well regarded"
            return "modestly rated"
        except:
            return "unrated"

    def short_desc(b, limit=120):
        d = b.get("description", "").strip()
        return d[:limit] + "…" if len(d) > limit else d

    t1, t2 = b1.get("title", "Book 1"), b2.get("title", "Book 2")
    a1, a2 = b1.get("authors", "Unknown"), b2.get("authors", "Unknown")
    g1 = (b1.get("categories") or b1.get("genre") or "General Fiction").split(",")[0].strip()
    g2 = (b2.get("categories") or b2.get("genre") or "General Fiction").split(",")[0].strip()
    r1_label, r2_label = rating_label(b1), rating_label(b2)
    d1, d2 = short_desc(b1), short_desc(b2)

    same_genre = g1.lower() == g2.lower()
    genre_note = (
        f"Both sit in the {g1} shelf, so if you enjoy that world you really can't go wrong with either."
        if same_genre else
        f"They live on different shelves — {g1} versus {g2} — so your mood today will probably decide for you."
    )

    lines = [
        f"Ah, two lovely choices! Let me lay them out side by side for you.",
        "",
        f"📖 **{t1}** by {a1} is a {r1_label} {g1} read. {d1}",
        "",
        f"📗 **{t2}** by {a2} is a {r2_label} {g2} read. {d2}",
        "",
        genre_note,
        "",
        f"If you want something {r1_label.replace('very ', '')}, **{t1}** is the stronger pick on ratings. "
        f"But if the description of **{t2}** speaks to you more, trust that instinct — the best book is always the one you're most excited to open!",
    ]
    return "\n".join(lines)


@router.post("/compare")
async def compare_books(req: CompareRequest):
    """Generate an instant structured comparison of two books — no LLM needed."""
    b1 = req.book1
    b2 = req.book2
    print(f"\n{'='*40}")
    print(f"⚖️  COMPARING: '{b1.get('title')}' vs '{b2.get('title')}' (deterministic)")
    print(f"{'='*40}")
    comparison = _format_comparison(b1, b2)
    print("✅ Comparison generated instantly.")
    return {"comparison": comparison}


