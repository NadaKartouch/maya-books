from fastapi import APIRouter, Query
from typing import List, Optional
from data import get_books

router = APIRouter()

STOP_WORDS = {
    "a","an","the","i","me","my","want","would","like","looking","for","book","books",
    "about","something","some","any","give","find","can","you","please","suggest",
    "read","reading","good","great","nice","set","in","is","are","was","with","and",
    "or","but","of","to","from","by","on","at","it","its","story","novel","genre",
}


def _score(book: dict, terms: List[str], phrases: List[str]) -> float:
    text = " ".join([
        book["title"], book["authors"], book["categories"],
        book["sub_genre"], book["description"]
    ]).lower()
    title_lower = book["title"].lower()
    score = 0.0
    for p in phrases:
        if p in text:        score += 3
        if p in title_lower: score += 4
    for w in terms:
        if w in text:        score += 1
        if w in title_lower: score += 2
    try:
        score += float(book["average_rating"]) * 0.2
    except (ValueError, TypeError):
        pass
    return score


def _top_rated(books, n=12):
    def rating(b):
        try: return float(b["average_rating"])
        except: return 0.0
    return sorted(books, key=rating, reverse=True)[:n]


@router.get("/search")
def search(q: str = Query(..., min_length=1), limit: int = 10):
    """Full-text search across title, author, description."""
    lower = q.lower()
    words   = [w for w in lower.split() if len(w) > 2 and w not in STOP_WORDS]
    phrases = [f"{words[i]} {words[i+1]}" for i in range(len(words)-1)]
    books   = get_books()
    scored  = [(b, _score(b, words, phrases)) for b in books]
    scored  = [(b, s) for b, s in scored if s > 0]
    scored.sort(key=lambda x: x[1], reverse=True)
    return [b for b, _ in scored[:limit]]


@router.get("/category/{name}")
def by_category(name: str, limit: int = 12):
    """Return top-rated books for a given category/genre."""
    books   = get_books()
    pattern = name.lower()
    matches = [
        b for b in books
        if pattern in (b["categories"] + " " + b["sub_genre"]).lower()
    ]
    pool = matches if matches else books
    return _top_rated(pool, limit)


@router.get("/similar")
def similar(titles: str = Query(...), limit: int = 8):
    """
    Return books similar to a comma-separated list of seed titles.
    Matches on shared genre/sub-genre and author.
    """
    seed_titles = {t.strip().lower() for t in titles.split(",")}
    books       = get_books()
    seeds       = [b for b in books if b["title"].lower() in seed_titles]

    genres  = set()
    authors = set()
    for s in seeds:
        for g in (s["categories"] + " " + s["sub_genre"]).split():
            genres.add(g.lower())
        authors.add(s["authors"].lower())

    def sim_score(b):
        if b["title"].lower() in seed_titles:
            return -1
        score = 0.0
        for g in (b["categories"] + " " + b["sub_genre"]).split():
            if g.lower() in genres: score += 2
        if b["authors"].lower() in authors: score += 3
        try: score += float(b["average_rating"]) * 0.5
        except: pass
        return score

    scored = sorted(books, key=sim_score, reverse=True)
    return [b for b in scored if b["title"].lower() not in seed_titles][:limit]


@router.get("/recommend")
def recommend(keywords: str = Query(...), limit: int = 8):
    """
    Keyword-based recommendation — used by the chat feature.
    Accepts a comma-separated list of terms.
    """
    terms_raw = [k.strip().lower() for k in keywords.split(",") if k.strip()]
    words     = [w for w in terms_raw if " " not in w]
    phrases   = [w for w in terms_raw if " " in w]
    books     = get_books()
    scored    = [(b, _score(b, words, phrases)) for b in books]
    scored    = [(b, s) for b, s in scored if s > 0]
    scored.sort(key=lambda x: x[1], reverse=True)
    result = [b for b, _ in scored[:limit]]
    return result if result else _top_rated(books, limit)
