"""
RAG Retriever — searches the vector store and returns relevant chunks with citations.
"""
from typing import Optional
import logging

logger = logging.getLogger(__name__)


class RAGRetriever:
    def __init__(self, top_k: int = 3, min_score: float = 0.3):
        self.top_k = top_k
        self.min_score = min_score

    def search(self, query: str) -> list[dict]:
        """
        Search the knowledge base for a query.
        Returns list of {content, metadata, score} dicts above min_score threshold.
        """
        from app.rag.embeddings import get_embedding_provider
        from app.rag.vector_store import get_vector_store

        try:
            embedder = get_embedding_provider()
            store = get_vector_store()

            if store.count() == 0:
                logger.warning("Vector store is empty. Run ingestion first.")
                return []

            query_embedding = embedder.embed(query)
            results = store.search(query_embedding, top_k=self.top_k)

            # Filter by minimum relevance score
            filtered = [r for r in results if r["score"] >= self.min_score]
            return filtered

        except Exception as e:
            logger.error(f"RAG search failed: {e}")
            return []

    def format_context(self, results: list[dict]) -> str:
        """Format retrieved chunks into a context string for the LLM."""
        if not results:
            return ""

        context_parts = []
        for i, result in enumerate(results, 1):
            meta = result["metadata"]
            context_parts.append(
                f"[Source {i}: {meta.get('document_name', 'Unknown')} — {meta.get('section', '')}]\n"
                f"{result['content']}"
            )

        return "\n\n".join(context_parts)

    def to_citations(self, results: list[dict]) -> list[dict]:
        """Convert results to citation objects for the API response."""
        citations = []
        for result in results:
            meta = result["metadata"]
            citations.append({
                "document_name": meta.get("document_name", "Knowledge Base"),
                "section": meta.get("section", ""),
                "chunk_id": meta.get("chunk_id", ""),
                "content": result["content"],
            })
        return citations


_retriever: Optional[RAGRetriever] = None


def get_retriever() -> RAGRetriever:
    global _retriever
    if _retriever is None:
        _retriever = RAGRetriever()
    return _retriever
