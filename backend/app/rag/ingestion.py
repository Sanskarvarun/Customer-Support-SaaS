"""
Document ingestion pipeline: read → extract → clean → chunk → embed → store.
Run via: python -m app.rag.ingestion
"""
import os
import re
import uuid
import logging
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


def extract_text_from_markdown(file_path: str) -> tuple[str, str]:
    """Extract text and document name from a markdown file."""
    with open(file_path, "r", encoding="utf-8") as f:
        content = f.read()
    doc_name = Path(file_path).stem.replace("_", " ").title()
    return content, doc_name


def clean_text(text: str) -> str:
    """Clean extracted text."""
    # Normalize whitespace
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(r"[ \t]+", " ", text)
    return text.strip()


def chunk_text(text: str, chunk_size: int = 500, overlap: int = 50) -> list[dict]:
    """
    Split text into overlapping chunks.
    Returns list of {content, section} dicts.
    """
    # Split by headings first to preserve section context
    sections = re.split(r"(?m)^(#{1,3} .+)$", text)

    chunks = []
    current_section = "Introduction"

    for part in sections:
        if re.match(r"^#{1,3} ", part):
            current_section = part.lstrip("#").strip()
            continue

        words = part.split()
        if not words:
            continue

        i = 0
        while i < len(words):
            chunk_words = words[i : i + chunk_size]
            chunk_content = " ".join(chunk_words).strip()
            if chunk_content:
                chunks.append({
                    "content": chunk_content,
                    "section": current_section,
                })
            i += chunk_size - overlap

    return chunks


def ingest_directory(knowledge_base_path: str) -> int:
    """
    Ingest all documents from the knowledge base directory.
    Returns number of chunks ingested.
    """
    from app.rag.embeddings import get_embedding_provider
    from app.rag.vector_store import get_vector_store

    embedder = get_embedding_provider()
    store = get_vector_store()

    kb_path = Path(knowledge_base_path)
    if not kb_path.exists():
        logger.error(f"Knowledge base path does not exist: {knowledge_base_path}")
        return 0

    # Find all supported files
    files = list(kb_path.glob("*.md")) + list(kb_path.glob("*.txt"))
    if not files:
        logger.warning(f"No documents found in {knowledge_base_path}")
        return 0

    all_documents = []

    for file_path in files:
        logger.info(f"Processing: {file_path.name}")
        try:
            text, doc_name = extract_text_from_markdown(str(file_path))
            text = clean_text(text)
            chunks = chunk_text(text)

            texts_to_embed = [c["content"] for c in chunks]
            embeddings = embedder.embed_batch(texts_to_embed)

            for idx, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
                chunk_id = f"{file_path.stem}_{idx}"
                all_documents.append({
                    "id": chunk_id,
                    "embedding": embedding,
                    "content": chunk["content"],
                    "metadata": {
                        "document_name": doc_name,
                        "section": chunk["section"],
                        "chunk_id": chunk_id,
                        "source_file": file_path.name,
                    },
                })
        except Exception as e:
            logger.error(f"Failed to process {file_path.name}: {e}")

    if all_documents:
        store.add_documents(all_documents)
        logger.info(f"Ingested {len(all_documents)} chunks from {len(files)} files")

    return len(all_documents)


if __name__ == "__main__":
    import sys
    import asyncio
    logging.basicConfig(level=logging.INFO)

    kb_path = sys.argv[1] if len(sys.argv) > 1 else "./knowledge_base"
    count = ingest_directory(kb_path)
    print(f"[OK] Ingested {count} document chunks into vector store")
