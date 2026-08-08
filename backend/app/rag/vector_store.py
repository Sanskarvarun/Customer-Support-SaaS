"""
Vector store abstraction — supports ChromaDB locally.
Modular design: swap for Qdrant/Pinecone by implementing VectorStore interface.
"""
from abc import ABC, abstractmethod
from typing import Optional
import logging

logger = logging.getLogger(__name__)


class VectorStore(ABC):
    @abstractmethod
    def add_documents(self, documents: list[dict]) -> None:
        """Add documents with embeddings to the vector store.
        Each document: {id, embedding, content, metadata}
        """
        pass

    @abstractmethod
    def search(self, query_embedding: list[float], top_k: int = 3) -> list[dict]:
        """Search for similar documents. Returns list of {content, metadata, score}."""
        pass

    @abstractmethod
    def count(self) -> int:
        """Return number of documents in store."""
        pass

    @abstractmethod
    def clear(self) -> None:
        """Remove all documents."""
        pass


class ChromaVectorStore(VectorStore):
    def __init__(self, path: str, collection_name: str = "knowledge_base"):
        import chromadb
        self.client = chromadb.PersistentClient(path=path)
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    def add_documents(self, documents: list[dict]) -> None:
        if not documents:
            return
        self.collection.add(
            ids=[doc["id"] for doc in documents],
            embeddings=[doc["embedding"] for doc in documents],
            documents=[doc["content"] for doc in documents],
            metadatas=[doc["metadata"] for doc in documents],
        )
        logger.info(f"Added {len(documents)} documents to ChromaDB")

    def search(self, query_embedding: list[float], top_k: int = 3) -> list[dict]:
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=min(top_k, self.collection.count()),
            include=["documents", "metadatas", "distances"],
        )
        if not results["documents"] or not results["documents"][0]:
            return []

        output = []
        for doc, meta, dist in zip(
            results["documents"][0],
            results["metadatas"][0],
            results["distances"][0],
        ):
            output.append({
                "content": doc,
                "metadata": meta,
                "score": 1 - dist,  # Convert distance to similarity
            })
        return output

    def count(self) -> int:
        return self.collection.count()

    def clear(self) -> None:
        self.collection.delete(where={"chunk_id": {"$ne": ""}})


# Singleton
_vector_store: Optional[ChromaVectorStore] = None


def get_vector_store() -> ChromaVectorStore:
    global _vector_store
    if _vector_store is None:
        from app.core.config import settings
        _vector_store = ChromaVectorStore(path=settings.CHROMA_PATH)
    return _vector_store
