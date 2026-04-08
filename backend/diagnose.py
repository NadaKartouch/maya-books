from vectorstore import get_collection

col = get_collection()
results = col.query(
    query_texts=["humorous comedy lighthearted fiction"],
    n_results=10,
    include=["metadatas", "distances", "documents"]
)

for meta, dist, doc in zip(results["metadatas"][0], results["distances"][0], results["documents"][0]):
    print(f"{dist:.3f} | {meta['title']} | {meta['categories']}")
    print(f"       {doc[:100]}")
    print()
