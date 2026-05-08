"""Document loader for ingesting knowledge base content."""

from typing import Any, Optional


class DocumentLoader:
    """Loads documents from various sources into the vector store."""

    @staticmethod
    def load_text(doc_id: str, content: str,
                  metadata: Optional[dict] = None) -> dict[str, Any]:
        """Load a text document."""
        return {
            "id": doc_id,
            "content": content,
            "metadata": metadata or {"source": "text", "type": "plain"},
        }

    @staticmethod
    def load_markdown(doc_id: str, content: str,
                      metadata: Optional[dict] = None) -> dict[str, Any]:
        """Load a markdown document."""
        return {
            "id": doc_id,
            "content": content,
            "metadata": metadata or {"source": "markdown", "type": "document"},
        }

    @staticmethod
    def chunk_text(text: str, chunk_size: int = 500,
                   overlap: int = 50) -> list[str]:
        """Split text into overlapping chunks."""
        chunks = []
        start = 0
        while start < len(text):
            end = start + chunk_size
            chunk = text[start:end]
            chunks.append(chunk)
            start += chunk_size - overlap
        return chunks

    @staticmethod
    def load_with_chunks(base_id: str, content: str,
                         metadata: Optional[dict] = None,
                         chunk_size: int = 500,
                         overlap: int = 50) -> list[dict[str, Any]]:
        """Load a document with automatic chunking."""
        chunks = DocumentLoader.chunk_text(content, chunk_size, overlap)
        documents = []
        for i, chunk in enumerate(chunks):
            doc_id = f"{base_id}_chunk_{i}"
            chunk_metadata = dict(metadata or {})
            chunk_metadata["chunk_index"] = i
            chunk_metadata["total_chunks"] = len(chunks)
            chunk_metadata["parent_id"] = base_id
            documents.append({
                "id": doc_id,
                "content": chunk,
                "metadata": chunk_metadata,
            })
        return documents
