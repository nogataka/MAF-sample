"""Anthropic provider implementation built on the ChatClientProtocol."""

from __future__ import annotations

import json
from typing import Any, Iterable, Sequence

from agent_framework import ChatAgent, ChatMessage, ChatResponse
from agent_framework import ChatClientProtocol
from anthropic import AsyncAnthropic

from .base import Provider, ProviderConfig, registry


def _message_to_anthropic(message: ChatMessage) -> tuple[str | None, dict[str, Any] | None]:
    if message.role == "system":
        return message.text, None

    if message.role == "tool":
        tool_id = None
        if message.additional_properties:
            tool_id = message.additional_properties.get("tool_call_id")
            tool_id = tool_id or message.additional_properties.get("tool_use_id")
        content = message.text or ""
        payload = {
            "role": "user",
            "content": [
                {
                    "type": "tool_result",
                    "tool_use_id": tool_id or "unknown_tool",
                    "content": content,
                }
            ],
        }
        return None, payload

    role = message.role if message.role in {"user", "assistant"} else "user"
    payload = {
        "role": role,
        "content": [{"type": "text", "text": message.text or ""}],
    }
    return None, payload


def _tool_to_anthropic(tool: Any) -> dict[str, Any]:
    name = getattr(tool, "name", getattr(tool, "__name__", "tool"))
    description = getattr(tool, "description", getattr(tool, "__doc__", "")) or ""

    schema = None
    if hasattr(tool, "metadata"):
        metadata = getattr(tool, "metadata")
        if hasattr(metadata, "model_dump"):
            data = metadata.model_dump()
            schema = data.get("parameters") or data.get("input_schema")
            name = data.get("name", name)
            description = data.get("description", description)
    if schema is None and hasattr(tool, "input_schema"):
        schema = getattr(tool, "input_schema")
    if schema is None and hasattr(tool, "json_schema"):
        schema = getattr(tool, "json_schema")
    if schema is None:
        schema = {"type": "object", "properties": {}, "required": []}

    return {
        "name": name,
        "description": description,
        "input_schema": schema,
    }


class AnthropicChatClient(ChatClientProtocol):
    """Minimal AsyncAnthropic-backed chat client with tool support."""

    def __init__(self, *, api_key: str, model_id: str, max_output_tokens: int = 4096) -> None:
        self._client = AsyncAnthropic(api_key=api_key)
        self._model_id = model_id
        self._max_output_tokens = max_output_tokens

    @property
    def additional_properties(self) -> dict[str, Any]:
        return {"provider": "anthropic", "model_id": self._model_id}

    async def get_response(
        self,
        messages: Sequence[ChatMessage],
        *,
        temperature: float | None = None,
        top_p: float | None = None,
        tools: Sequence | None = None,
        tool_choice: Any | None = None,
        max_output_tokens: int | None = None,
        **_: Any,
    ) -> ChatResponse:
        system_parts: list[str] = []
        request_messages: list[dict[str, Any]] = []

        for message in messages:
            system_part, payload = _message_to_anthropic(message)
            if system_part:
                system_parts.append(system_part)
            if payload:
                request_messages.append(payload)

        request: dict[str, Any] = {
            "model": self._model_id,
            "messages": request_messages,
            "max_output_tokens": max_output_tokens or self._max_output_tokens,
        }
        system_prompt = "\n".join(system_parts).strip()
        if system_prompt:
            request["system"] = system_prompt

        if temperature is not None:
            request["temperature"] = float(temperature)
        if top_p is not None:
            request["top_p"] = float(top_p)

        if tools:
            request["tools"] = [_tool_to_anthropic(tool) for tool in tools]
            if tool_choice:
                request["tool_choice"] = tool_choice

        response = await self._client.messages.create(**request)

        text_chunks: list[str] = []
        tool_calls: list[dict[str, Any]] = []

        for block in response.content:
            if block["type"] == "text":
                text_chunks.append(block.get("text") or "")
            elif block["type"] == "tool_use":
                tool_calls.append(
                    {
                        "id": block["id"],
                        "type": "function",
                        "function": {
                            "name": block.get("name", "tool"),
                            "arguments": json.dumps(block.get("input") or {}),
                        },
                    }
                )

        text = "\n".join(chunk for chunk in text_chunks if chunk).strip()

        additional = {
            "tool_calls": tool_calls,
            "stop_reason": response.stop_reason,
            "usage": getattr(response, "usage", None),
        }

        return ChatResponse(text=text or None, additional_properties=additional, raw_response=response)

    async def get_streaming_response(self, *_, **__):  # type: ignore[override]
        raise NotImplementedError("Streaming responses are not implemented for Anthropic chats")


class AnthropicProvider(Provider):
    def __init__(self) -> None:
        super().__init__(
            name="anthropic",
            default_model="claude-3-5-sonnet-20241022",
            available_models=(
                "claude-3-5-sonnet-20241022",
                "claude-3-5-haiku-20241022",
                "claude-3-opus-20240229",
                "claude-3-haiku-20240307",
            ),
        )

    def create_agent(
        self,
        config: ProviderConfig,
        *,
        instructions: str,
        tools: Sequence,
        middleware: Iterable,
        agent_name: str = "coding-agent",
    ) -> ChatAgent:
        if not config.api_key:
            raise ValueError("Anthropic API key is required. Set ANTHROPIC_API_KEY or configure via CLI.")

        client = AnthropicChatClient(api_key=config.api_key, model_id=self.resolve_model(config.model))
        return ChatAgent(
            chat_client=client,
            name=agent_name,
            instructions=instructions,
            tools=list(tools),
            function_middleware=list(middleware),
            temperature=config.temperature,
        )


def register() -> None:
    registry.register(AnthropicProvider())


register()

__all__ = ["AnthropicProvider", "AnthropicChatClient"]
