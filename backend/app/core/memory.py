"""Agent memory management - short-term and long-term memory."""

from datetime import datetime
from typing import Any, Optional
from uuid import uuid4

from pydantic import BaseModel, Field


class MemoryEntry(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    agent_id: str
    memory_type: str = "short_term"  # short_term | long_term
    key: str
    content: Any
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    expires_at: Optional[datetime] = None


class AgentMemory:
    """Manages both short-term and long-term memory for agents."""

    def __init__(self, agent_id: str, max_short_term: int = 50):
        self.agent_id = agent_id
        self.max_short_term = max_short_term
        self._short_term: list[MemoryEntry] = []
        self._long_term: dict[str, MemoryEntry] = {}

    def add_short_term(self, key: str, content: Any,
                       metadata: Optional[dict] = None) -> MemoryEntry:
        """Add a short-term memory entry."""
        entry = MemoryEntry(
            agent_id=self.agent_id,
            memory_type="short_term",
            key=key,
            content=content,
            metadata=metadata or {},
        )
        self._short_term.append(entry)

        # Evict oldest if over limit
        if len(self._short_term) > self.max_short_term:
            self._short_term = self._short_term[-self.max_short_term:]

        return entry

    def add_long_term(self, key: str, content: Any,
                      metadata: Optional[dict] = None) -> MemoryEntry:
        """Add or update a long-term memory entry."""
        entry = MemoryEntry(
            agent_id=self.agent_id,
            memory_type="long_term",
            key=key,
            content=content,
            metadata=metadata or {},
        )
        self._long_term[key] = entry
        return entry

    def get_short_term(self, key: Optional[str] = None,
                       limit: int = 10) -> list[MemoryEntry]:
        """Get recent short-term memories."""
        if key:
            entries = [e for e in self._short_term if e.key == key]
        else:
            entries = self._short_term
        return entries[-limit:]

    def get_long_term(self, key: str) -> Optional[MemoryEntry]:
        """Get a long-term memory entry by key."""
        return self._long_term.get(key)

    def get_recent_context(self, limit: int = 20) -> str:
        """Get recent memories formatted as context string."""
        recent = self._short_term[-limit:]
        lines = []
        for entry in recent:
            timestamp = entry.created_at.strftime("%H:%M:%S")
            content_str = str(entry.content)[:200]
            lines.append(f"[{timestamp}] {entry.key}: {content_str}")
        return "\n".join(lines)

    def search(self, query: str, memory_type: Optional[str] = None) -> list[MemoryEntry]:
        """Simple keyword-based memory search."""
        query = query.lower()
        results = []

        if memory_type in (None, "short_term"):
            for entry in self._short_term:
                if query in str(entry.content).lower() or query in entry.key.lower():
                    results.append(entry)

        if memory_type in (None, "long_term"):
            for entry in self._long_term.values():
                if query in str(entry.content).lower() or query in entry.key.lower():
                    results.append(entry)

        return results

    def clear_short_term(self) -> None:
        """Clear all short-term memories."""
        self._short_term = []

    def get_all_long_term(self) -> dict[str, MemoryEntry]:
        """Get all long-term memories."""
        return dict(self._long_term)
