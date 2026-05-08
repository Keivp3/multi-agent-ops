"""Vector store abstraction for RAG-based knowledge retrieval."""

from typing import Any, Optional

import chromadb
from chromadb.config import Settings as ChromaSettings

from app.config import settings


class VectorStore:
    """ChromaDB-based vector store for knowledge retrieval."""

    def __init__(self, path: Optional[str] = None,
                 collection_name: Optional[str] = None):
        self.path = path or settings.chroma_path
        self.collection_name = collection_name or "agent_knowledge"
        self._client: Optional[chromadb.Client] = None
        self._collection = None

    def connect(self) -> None:
        """Initialize ChromaDB client and collection."""
        self._client = chromadb.PersistentClient(
            path=self.path,
            settings=ChromaSettings(anonymized_telemetry=False),
        )
        self._collection = self._client.get_or_create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    def add_document(self, doc_id: str, content: str,
                     metadata: Optional[dict] = None) -> None:
        """Add a document to the vector store."""
        if not self._collection:
            self.connect()
        self._collection.add(
            documents=[content],
            metadatas=[metadata or {}],
            ids=[doc_id],
        )

    def add_documents(self, documents: list[dict[str, Any]]) -> None:
        """Add multiple documents at once.

        Each document should have: id, content, and optional metadata.
        """
        if not self._collection:
            self.connect()
        ids = [doc["id"] for doc in documents]
        contents = [doc["content"] for doc in documents]
        metadatas = [doc.get("metadata", {}) for doc in documents]
        self._collection.add(
            documents=contents,
            metadatas=metadatas,
            ids=ids,
        )

    def search(self, query: str, n_results: int = 5,
               filter_criteria: Optional[dict] = None) -> list[dict[str, Any]]:
        """Search for similar documents."""
        if not self._collection:
            self.connect()
        results = self._collection.query(
            query_texts=[query],
            n_results=n_results,
            where=filter_criteria,
        )
        documents = []
        if results["documents"]:
            for i, doc in enumerate(results["documents"][0]):
                documents.append({
                    "id": results["ids"][0][i],
                    "content": doc,
                    "metadata": results["metadatas"][0][i] if results["metadatas"] else {},
                    "distance": results["distances"][0][i] if results["distances"] else 0,
                })
        return documents

    def delete_document(self, doc_id: str) -> None:
        """Delete a document from the store."""
        if not self._collection:
            self.connect()
        self._collection.delete(ids=[doc_id])

    def get_collection_info(self) -> dict[str, Any]:
        """Get collection information."""
        if not self._collection:
            self.connect()
        return {
            "name": self._collection.name,
            "count": self._collection.count(),
            "metadata": self._collection.metadata,
        }

    def close(self) -> None:
        """Close the vector store connection."""
        self._client = None
        self._collection = None


# Global singleton
vector_store = VectorStore()
