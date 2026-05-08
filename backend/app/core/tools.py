"""Tool definitions and registry for agents."""

from abc import ABC, abstractmethod
from typing import Any, Optional


class Tool(ABC):
    """Base class for all agent tools."""

    name: str = ""
    description: str = ""
    parameters: dict[str, Any] = {}

    @abstractmethod
    async def execute(self, **kwargs) -> Any:
        ...

    def to_openai_tool(self) -> dict[str, Any]:
        """Convert to OpenAI tool format for LLM function calling."""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters,
            },
        }


class ToolRegistry:
    """Registry for managing available tools."""

    def __init__(self):
        self._tools: dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        """Register a tool."""
        self._tools[tool.name] = tool

    def get(self, name: str) -> Optional[Tool]:
        """Get a tool by name."""
        return self._tools.get(name)

    def get_all(self) -> list[Tool]:
        """Get all registered tools."""
        return list(self._tools.values())

    def get_by_names(self, names: list[str]) -> list[Tool]:
        """Get tools by list of names."""
        return [self._tools[name] for name in names if name in self._tools]

    def to_openai_tools(self, tool_names: Optional[list[str]] = None) -> list[dict[str, Any]]:
        """Convert tools to OpenAI format."""
        tools = self.get_by_names(tool_names) if tool_names else self.get_all()
        return [t.to_openai_tool() for t in tools]


# Global tool registry
tool_registry = ToolRegistry()
