"""
Embeddings module — generates vector embeddings for text.
"""
import logging
from typing import Optional

from app.core.config import settings

logger = logging.getLogger(__name__)


class EmbeddingProvider:
    """Generates embeddings using configured provider."""

    def __init__(self):
        self.provider = settings.EMBEDDING_PROVIDER
        self.model = settings.EMBEDDING_MODEL
        self._client = None
        self._st_model = None

    def _get_openai_client(self):
        if self._client is None:
            from openai import OpenAI
            self._client = OpenAI(api_key=settings.LLM_API_KEY)
        return self._client

    def _get_st_model(self):
        if self._st_model is None:
            import chromadb.utils.embedding_functions as embedding_functions
            self._st_model = embedding_functions.DefaultEmbeddingFunction()
        return self._st_model

    def embed(self, text: str) -> list[float]:
        """Generate embedding for a single text string."""
        if self.provider == "openai":
            client = self._get_openai_client()
            response = client.embeddings.create(model=self.model, input=text)
            return response.data[0].embedding
        else:
            model = self._get_st_model()
            # DefaultEmbeddingFunction expects a list of texts and returns a list of embeddings
            return model([text])[0]

    def embed_batch(self, texts: list[str]) -> list[list[float]]:
        """Generate embeddings for a batch of texts."""
        if self.provider == "openai":
            client = self._get_openai_client()
            response = client.embeddings.create(model=self.model, input=texts)
            return [item.embedding for item in sorted(response.data, key=lambda x: x.index)]
        else:
            model = self._get_st_model()
            return model(texts)


_embedding_provider: Optional[EmbeddingProvider] = None


def get_embedding_provider() -> EmbeddingProvider:
    global _embedding_provider
    if _embedding_provider is None:
        _embedding_provider = EmbeddingProvider()
    return _embedding_provider
