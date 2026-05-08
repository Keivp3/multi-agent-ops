"""LLM abstraction layer for multi-model support."""

import json
from abc import ABC, abstractmethod
from typing import Any, AsyncIterator, Optional

import httpx

from app.config import settings


class BaseLLM(ABC):
    """Abstract base class for LLM providers."""

    @abstractmethod
    async def chat(self, messages: list[dict[str, str]], **kwargs) -> str:
        """Send a chat completion request and return the response text."""
        ...

    @abstractmethod
    async def chat_stream(self, messages: list[dict[str, str]],
                          **kwargs) -> AsyncIterator[str]:
        """Send a chat completion request and stream the response."""
        ...

    @abstractmethod
    async def chat_with_tools(self, messages: list[dict[str, str]],
                              tools: list[dict[str, Any]], **kwargs) -> dict[str, Any]:
        """Send a chat completion request with tool definitions."""
        ...


class OllamaLLM(BaseLLM):
    """LLM implementation using Ollama API."""

    def __init__(self, base_url: Optional[str] = None,
                 model: Optional[str] = None,
                 temperature: Optional[float] = None,
                 max_tokens: Optional[int] = None):
        self.base_url = (base_url or settings.llm.ollama_base_url).rstrip("/")
        self.model = model or settings.llm.ollama_model
        self.temperature = temperature or settings.llm.temperature
        self.max_tokens = max_tokens or settings.llm.max_tokens
        self.client = httpx.AsyncClient(timeout=120.0)

    async def chat(self, messages: list[dict[str, str]], **kwargs) -> str:
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": kwargs.get("temperature", self.temperature),
            "max_tokens": kwargs.get("max_tokens", self.max_tokens),
            "stream": False,
        }
        response = await self.client.post(
            f"{self.base_url}/v1/chat/completions",
            json=payload,
        )
        response.raise_for_status()
        data = response.json()
        return data["choices"][0]["message"]["content"]

    async def chat_stream(self, messages: list[dict[str, str]],
                          **kwargs) -> AsyncIterator[str]:
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": kwargs.get("temperature", self.temperature),
            "max_tokens": kwargs.get("max_tokens", self.max_tokens),
            "stream": True,
        }
        async with self.client.stream(
            "POST",
            f"{self.base_url}/v1/chat/completions",
            json=payload,
        ) as response:
            response.raise_for_status()
            async for line in response.aiter_lines():
                if line.startswith("data: "):
                    data_str = line[6:]
                    if data_str.strip() == "[DONE]":
                        break
                    try:
                        data = json.loads(data_str)
                        delta = data["choices"][0].get("delta", {})
                        content = delta.get("content", "")
                        if content:
                            yield content
                    except (json.JSONDecodeError, KeyError):
                        continue

    async def chat_with_tools(self, messages: list[dict[str, str]],
                              tools: list[dict[str, Any]], **kwargs) -> dict[str, Any]:
        payload = {
            "model": self.model,
            "messages": messages,
            "tools": tools,
            "temperature": kwargs.get("temperature", self.temperature),
            "max_tokens": kwargs.get("max_tokens", self.max_tokens),
            "stream": False,
        }
        response = await self.client.post(
            f"{self.base_url}/v1/chat/completions",
            json=payload,
        )
        response.raise_for_status()
        data = response.json()
        message = data["choices"][0]["message"]
        return {
            "content": message.get("content", ""),
            "tool_calls": message.get("tool_calls", []),
        }

    async def close(self) -> None:
        await self.client.aclose()


class OpenAILLM(BaseLLM):
    """LLM implementation using OpenAI-compatible API."""

    def __init__(self, base_url: Optional[str] = None,
                 api_key: Optional[str] = None,
                 model: Optional[str] = None,
                 temperature: Optional[float] = None,
                 max_tokens: Optional[int] = None):
        self.base_url = (base_url or settings.llm.openai_base_url).rstrip("/")
        self.api_key = api_key or settings.llm.openai_api_key
        self.model = model or settings.llm.openai_model
        self.temperature = temperature or settings.llm.temperature
        self.max_tokens = max_tokens or settings.llm.max_tokens
        self.client = httpx.AsyncClient(timeout=120.0)

    async def chat(self, messages: list[dict[str, str]], **kwargs) -> str:
        headers = {"Authorization": f"Bearer {self.api_key}"}
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": kwargs.get("temperature", self.temperature),
            "max_tokens": kwargs.get("max_tokens", self.max_tokens),
        }
        response = await self.client.post(
            f"{self.base_url}/chat/completions",
            json=payload,
            headers=headers,
        )
        response.raise_for_status()
        data = response.json()
        return data["choices"][0]["message"]["content"]

    async def chat_stream(self, messages: list[dict[str, str]],
                          **kwargs) -> AsyncIterator[str]:
        headers = {"Authorization": f"Bearer {self.api_key}"}
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": kwargs.get("temperature", self.temperature),
            "max_tokens": kwargs.get("max_tokens", self.max_tokens),
            "stream": True,
        }
        async with self.client.stream(
            "POST",
            f"{self.base_url}/chat/completions",
            json=payload,
            headers=headers,
        ) as response:
            response.raise_for_status()
            async for line in response.aiter_lines():
                if line.startswith("data: "):
                    data_str = line[6:]
                    if data_str.strip() == "[DONE]":
                        break
                    try:
                        data = json.loads(data_str)
                        delta = data["choices"][0].get("delta", {})
                        content = delta.get("content", "")
                        if content:
                            yield content
                    except (json.JSONDecodeError, KeyError):
                        continue

    async def chat_with_tools(self, messages: list[dict[str, str]],
                              tools: list[dict[str, Any]], **kwargs) -> dict[str, Any]:
        headers = {"Authorization": f"Bearer {self.api_key}"}
        payload = {
            "model": self.model,
            "messages": messages,
            "tools": tools,
            "temperature": kwargs.get("temperature", self.temperature),
            "max_tokens": kwargs.get("max_tokens", self.max_tokens),
        }
        response = await self.client.post(
            f"{self.base_url}/chat/completions",
            json=payload,
            headers=headers,
        )
        response.raise_for_status()
        data = response.json()
        message = data["choices"][0]["message"]
        return {
            "content": message.get("content", ""),
            "tool_calls": message.get("tool_calls", []),
        }

    async def close(self) -> None:
        await self.client.aclose()


def create_llm(provider: Optional[str] = None) -> BaseLLM:
    """Factory function to create the appropriate LLM instance."""
    provider = provider or settings.llm.provider
    if provider == "openai":
        return OpenAILLM()
    return OllamaLLM()
