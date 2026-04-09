"""
vectorstore.py — ChromaDB + Ollama embeddings layer.

Provides a single get_collection() that returns the persistent Chroma
collection, and a semantic_search() helper used by the routers.
"""
import chromadb
import pathlib
from chromadb.utils.embedding_functions import OllamaEmbeddingFunction

CHROMA_PATH  = pathlib.Path(__file__).parent / "chroma_db"
COLLECTION   = "books"
EMBED_MODEL  = "nomic-embed-text"   # pull with: ollama pull nomic-embed-text
OLLAMA_URL   = "http://localhost:11434"

_client     = None
_collection = None


def _embed_fn():
    return OllamaEmbeddingFunction(
        url=f"{OLLAMA_URL}/api/embeddings",
        model_name=EMBED_MODEL,
    )


def get_collection():
    global _client, _collection
    if _collection is not None:
        return _collection
    _client = chromadb.PersistentClient(path=str(CHROMA_PATH))
    _collection = _client.get_or_create_collection(
        name=COLLECTION,
        embedding_function=_embed_fn(),
        metadata={"hnsw:space": "cosine"},
    )
    return _collection


def semantic_search(query: str, n: int = 8, where: dict = None, threshold: float = 0.7) -> list[dict]:
    """
    Run a semantic similarity search and return book dicts.
    Results with cosine distance above `threshold` are filtered out —
    i.e. only books genuinely similar to the query are returned.
    Returns an empty list if nothing is close enough.
    """
    col = get_collection()
    kwargs = dict(
        query_texts=[query],
        n_results=min(n, col.count()),
        include=["metadatas", "distances"],
    )
    if where:
        kwargs["where"] = where
    results = col.query(**kwargs)

    books = []
    for meta, dist in zip(results["metadatas"][0], results["distances"][0]):
        if dist <= threshold:
            books.append(meta)
    return books
