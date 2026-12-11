"""Shared ChromaDB client and embedding function."""
import chromadb
from chromadb.utils import embedding_functions

from app.config import settings

_client = chromadb.PersistentClient(path=settings.chroma_dir)

# all-MiniLM-L6-v2 run through ONNX: no PyTorch needed, works on Intel Macs
_embed = embedding_functions.DefaultEmbeddingFunction()


def collection(name: str):
    """Get (or create) a collection that uses cosine similarity."""
    return _client.get_or_create_collection(
        name=name,
        embedding_function=_embed,
        metadata={"hnsw:space": "cosine"},
    )
