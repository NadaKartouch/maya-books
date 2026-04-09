from vectorstore import get_collection, semantic_search

col = get_collection()

# 1. What does the search actually return for history?
print("=== semantic_search('History') ===")
results = col.query(
    query_texts=["History"],
    n_results=8,
    include=["metadatas", "distances"]
)
for meta, dist in zip(results["metadatas"][0], results["distances"][0]):
    print(f"  {dist:.3f} | {meta['title']} | {meta['categories']}")

print()

# 2. How many books have history-related categories?
all_books = col.get(limit=5000, include=["metadatas"])
history_books = [
    m for m in all_books["metadatas"]
    if any(kw in (m.get("categories","") + " " + m.get("sub_genre","")).lower()
           for kw in ["history", "histor", "war", "ancient", "medieval", "world war"])
]
print(f"=== Books with history-related categories: {len(history_books)} ===")
for b in history_books[:10]:
    print(f"  {b['title']} | {b['categories']}")

print()

# 3. What query does the system actually build for history?
from routers.chat import _build_query, _extract_state
state = _extract_state([], "history book for my husband", False)
print(f"=== Extracted state: {state} ===")
query = _build_query(state)
print(f"=== Built query: {repr(query)} ===")
print()
print("=== semantic_search with built query ===")
results2 = semantic_search(query, n=8)
for b in results2:
    print(f"  {b['title']} | {b['categories']}")
