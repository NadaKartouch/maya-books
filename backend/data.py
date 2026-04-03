"""
data.py — loads and indexes books.csv once at startup.
Place books.csv in the backend/ folder (or adjust CSV_PATH).
"""
import csv
import pathlib
from functools import lru_cache
from typing import List, Dict

CSV_PATH = pathlib.Path(__file__).parent / "books.csv"


def _load() -> List[Dict]:
    if not CSV_PATH.exists():
        return _sample_books()
    books = []
    with open(CSV_PATH, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            title   = row.get("Title")   or row.get("title",   "")
            authors = row.get("Author")  or row.get("authors", "")
            if not title or not authors:
                continue
            books.append({
                "title":          title,
                "authors":        authors,
                "categories":     row.get("Genre")        or row.get("categories",     ""),
                "sub_genre":      row.get("Sub-Genre",    ""),
                "description":    row.get("Description")  or row.get("description",    ""),
                "average_rating": row.get("Rating")       or row.get("average_rating", ""),
                "num_ratings":    row.get("No. of ratings") or row.get("ratings_count", ""),
                "thumbnail":      row.get("URL")          or row.get("thumbnail",      ""),
            })
    return books


@lru_cache(maxsize=1)
def get_books() -> List[Dict]:
    return _load()


def _sample_books() -> List[Dict]:
    return [
        {"title": "The Great Gatsby",      "authors": "F. Scott Fitzgerald", "categories": "Fiction",         "sub_genre": "Classics",   "description": "A story of the fabulously wealthy Jay Gatsby.", "average_rating": "3.9", "num_ratings": "", "thumbnail": ""},
        {"title": "To Kill a Mockingbird", "authors": "Harper Lee",          "categories": "Fiction",         "sub_genre": "Classics",   "description": "A childhood in a sleepy Southern town.",        "average_rating": "4.3", "num_ratings": "", "thumbnail": ""},
        {"title": "1984",                  "authors": "George Orwell",       "categories": "Science Fiction", "sub_genre": "Dystopia",   "description": "A dystopian cautionary tale.",                  "average_rating": "4.2", "num_ratings": "", "thumbnail": ""},
        {"title": "Pride and Prejudice",   "authors": "Jane Austen",         "categories": "Romance",         "sub_genre": "Classics",   "description": "A romantic novel of manners.",                  "average_rating": "4.3", "num_ratings": "", "thumbnail": ""},
        {"title": "The Hobbit",            "authors": "J.R.R. Tolkien",      "categories": "Fantasy",         "sub_genre": "Adventure",  "description": "Adventures of hobbit Bilbo Baggins.",           "average_rating": "4.3", "num_ratings": "", "thumbnail": ""},
        {"title": "Dune",                  "authors": "Frank Herbert",       "categories": "Science Fiction", "sub_genre": "Adventure",  "description": "An epic science fiction saga.",                 "average_rating": "4.2", "num_ratings": "", "thumbnail": ""},
    ]
