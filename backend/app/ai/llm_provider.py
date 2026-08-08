"""
LLM Provider abstraction layer.
Supports: openai, anthropic, gemini
Switch via LLM_PROVIDER environment variable.
"""
from abc import ABC, abstractmethod
from typing import Any, Optional
import json
import logging

from app.core.config import settings

logger = logging.getLogger(__name__)


class LLMMessage:
    def __init__(self, role: str, content: str):
        self.role = role
        self.content = content


class LLMResponse:
    def __init__(
        self,
        content: str,
        tool_calls: Optional[list] = None,
        raw_tool_calls: Optional[list] = None,
        finish_reason: Optional[str] = None,
    ):
        self.content = content
        self.tool_calls = tool_calls or []
        self.raw_tool_calls = raw_tool_calls  # raw provider objects for history
        self.finish_reason = finish_reason


class BaseLLMProvider(ABC):
    @abstractmethod
    async def chat(
        self,
        messages: list[dict],
        tools: Optional[list[dict]] = None,
        system: Optional[str] = None,
    ) -> LLMResponse:
        pass

    @abstractmethod
    async def embed(self, text: str) -> list[float]:
        pass


class OpenAIProvider(BaseLLMProvider):
    def __init__(self):
        from openai import AsyncOpenAI
        kwargs = {"api_key": settings.LLM_API_KEY}
        if settings.OPENAI_BASE_URL:
            kwargs["base_url"] = settings.OPENAI_BASE_URL
        self.client = AsyncOpenAI(**kwargs)
        self.model = settings.LLM_MODEL
        self.embedding_model = settings.EMBEDDING_MODEL

    async def chat(
        self,
        messages: list[dict],
        tools: Optional[list[dict]] = None,
        system: Optional[str] = None,
    ) -> LLMResponse:
        formatted_messages = []
        if system:
            formatted_messages.append({"role": "system", "content": system})
        formatted_messages.extend(messages)

        kwargs: dict[str, Any] = {
            "model": self.model,
            "messages": formatted_messages,
        }
        if tools:
            kwargs["tools"] = tools
            kwargs["tool_choice"] = "auto"

        response = await self.client.chat.completions.create(**kwargs)
        choice = response.choices[0]
        message = choice.message

        tool_calls = []
        if message.tool_calls:
            for tc in message.tool_calls:
                tool_calls.append({
                    "id": tc.id,
                    "name": tc.function.name,
                    "arguments": json.loads(tc.function.arguments),
                })

        return LLMResponse(
            content=message.content or "",
            tool_calls=tool_calls,
            raw_tool_calls=message.tool_calls,  # keep original for history
            finish_reason=choice.finish_reason,
        )

    async def embed(self, text: str) -> list[float]:
        response = await self.client.embeddings.create(
            model=self.embedding_model,
            input=text,
        )
        return response.data[0].embedding


class AnthropicProvider(BaseLLMProvider):
    def __init__(self):
        import anthropic
        self.client = anthropic.AsyncAnthropic(api_key=settings.LLM_API_KEY)
        self.model = settings.LLM_MODEL

    async def chat(
        self,
        messages: list[dict],
        tools: Optional[list[dict]] = None,
        system: Optional[str] = None,
    ) -> LLMResponse:
        # Convert OpenAI-style tools to Anthropic format
        anthropic_tools = []
        if tools:
            for t in tools:
                if t.get("type") == "function":
                    fn = t["function"]
                    anthropic_tools.append({
                        "name": fn["name"],
                        "description": fn.get("description", ""),
                        "input_schema": fn.get("parameters", {}),
                    })

        kwargs: dict[str, Any] = {
            "model": self.model,
            "max_tokens": 2048,
            "messages": messages,
        }
        if system:
            kwargs["system"] = system
        if anthropic_tools:
            kwargs["tools"] = anthropic_tools

        response = await self.client.messages.create(**kwargs)

        content_text = ""
        tool_calls = []
        for block in response.content:
            if block.type == "text":
                content_text = block.text
            elif block.type == "tool_use":
                tool_calls.append({
                    "id": block.id,
                    "name": block.name,
                    "arguments": block.input,
                })

        return LLMResponse(
            content=content_text,
            tool_calls=tool_calls,
            finish_reason=response.stop_reason,
        )

    async def embed(self, text: str) -> list[float]:
        # Anthropic doesn't have embeddings — fall back to sentence-transformers
        from sentence_transformers import SentenceTransformer
        model = SentenceTransformer("all-MiniLM-L6-v2")
        return model.encode(text).tolist()


class GeminiProvider(BaseLLMProvider):
    def __init__(self):
        import google.generativeai as genai
        genai.configure(api_key=settings.LLM_API_KEY)
        self.model_name = settings.LLM_MODEL
        import google.generativeai as genai
        self.genai = genai

    async def chat(
        self,
        messages: list[dict],
        tools: Optional[list[dict]] = None,
        system: Optional[str] = None,
    ) -> LLMResponse:
        import asyncio
        model = self.genai.GenerativeModel(
            model_name=self.model_name,
            system_instruction=system,
        )
        # Convert messages to Gemini format
        history = []
        for msg in messages[:-1]:
            role = "user" if msg["role"] == "user" else "model"
            history.append({"role": role, "parts": [msg["content"]]})

        last_msg = messages[-1]["content"] if messages else ""
        chat = model.start_chat(history=history)

        loop = asyncio.get_event_loop()
        response = await loop.run_in_executor(None, lambda: chat.send_message(last_msg))

        return LLMResponse(
            content=response.text,
            tool_calls=[],
            finish_reason="stop",
        )

    async def embed(self, text: str) -> list[float]:
        import asyncio
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(
            None,
            lambda: self.genai.embed_content(
                model="models/text-embedding-004",
                content=text,
            )
        )
        return result["embedding"]


def get_llm_provider() -> BaseLLMProvider:
    """Factory function — returns configured LLM provider."""
    provider = settings.LLM_PROVIDER.lower()
    if provider == "openai":
        return OpenAIProvider()
    elif provider == "anthropic":
        return AnthropicProvider()
    elif provider == "gemini":
        return GeminiProvider()
    else:
        raise ValueError(f"Unsupported LLM_PROVIDER: {provider}")


# Singleton instance
_llm_provider: Optional[BaseLLMProvider] = None


def llm() -> BaseLLMProvider:
    global _llm_provider
    if _llm_provider is None:
        _llm_provider = get_llm_provider()
    return _llm_provider
