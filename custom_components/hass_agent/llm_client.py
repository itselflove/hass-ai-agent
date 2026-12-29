"""OpenAI-compatible chat completions client for HASS AI Agent."""

from dataclasses import dataclass, field
import json
from typing import Any

import httpx2

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.httpx_client import get_async_client

from .const import (
    CONF_API_KEY,
    CONF_BASE_URL,
    CONF_MAX_TOKENS,
    CONF_MODEL,
    CONF_TEMPERATURE,
    CONF_TIMEOUT,
    LOGGER,
)


@dataclass
class ToolCall:
    """A tool call requested by the model."""

    id: str
    name: str
    arguments: dict[str, Any]


@dataclass
class ChatCompletion:
    """A chat completion response."""

    content: str | None = None
    tool_calls: list[ToolCall] = field(default_factory=list)
    finish_reason: str | None = None


class HassAgentLLMClient:
    """Client for OpenAI-compatible /chat/completions endpoints."""

    def __init__(self, hass: HomeAssistant, data: dict[str, Any]) -> None:
        """Initialize the client from config entry data."""
        self._hass = hass
        self._base_url: str = data[CONF_BASE_URL].rstrip("/")
        self._api_key: str = data.get(CONF_API_KEY) or ""
        self._model: str = data[CONF_MODEL]
        self._temperature: float = data.get(CONF_TEMPERATURE, 0.7)
        self._max_tokens: int = data.get(CONF_MAX_TOKENS, 4096)
        self._timeout: float = data.get(CONF_TIMEOUT, 120)

    @property
    def model(self) -> str:
        """Return the configured model id."""
        return self._model

    def _headers(self) -> dict[str, str]:
        """Return request headers."""
        headers = {"Content-Type": "application/json"}
        if self._api_key:
            headers["Authorization"] = f"Bearer {self._api_key}"
        return headers

    async def async_test_connection(self) -> bool:
        """Check that the server is reachable.

        Returns True when any HTTP response is received (the server is up,
        even if it does not implement /models). Raises on connection errors.
        """
        client = get_async_client(self._hass)
        url = f"{self._base_url}/models"
        try:
            response = await client.get(url, headers=self._headers(), timeout=10)
        except httpx2.HTTPError as err:
            raise HomeAssistantError(
                f"Cannot reach the LLM server at {url}: {err}"
            ) from err

        if response.status_code in (401, 403):
            raise HomeAssistantError(
                f"Authentication failed for the LLM server (HTTP {response.status_code})"
            )

        LOGGER.debug("Connection test to %s: HTTP %s", url, response.status_code)
        return True

    async def async_chat(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
    ) -> ChatCompletion:
        """Send a chat completion request and return the parsed response."""
        payload: dict[str, Any] = {
            "model": self._model,
            "messages": messages,
            "temperature": self._temperature,
            "max_tokens": self._max_tokens,
        }
        if tools:
            payload["tools"] = tools
            payload["tool_choice"] = "auto"

        client = get_async_client(self._hass)
        url = f"{self._base_url}/chat/completions"

        try:
            response = await client.post(
                url,
                json=payload,
                headers=self._headers(),
                timeout=self._timeout,
            )
        except httpx2.HTTPError as err:
            raise HomeAssistantError(
                f"Error talking to the LLM server at {url}: {err}"
            ) from err

        if response.status_code != 200:
            raise HomeAssistantError(
                f"LLM server returned HTTP {response.status_code}: "
                f"{response.text[:300]}"
            )

        try:
            data = response.json()
        except json.JSONDecodeError as err:
            raise HomeAssistantError(
                f"LLM server returned invalid JSON: {response.text[:300]}"
            ) from err

        return self._parse_response(data)

    def _parse_response(self, data: dict[str, Any]) -> ChatCompletion:
        """Parse an OpenAI chat completions response."""
        try:
            choice = data["choices"][0]
            message = choice["message"]
        except (KeyError, IndexError) as err:
            raise HomeAssistantError(
                f"Unexpected response format from LLM server: {data}"
            ) from err

        tool_calls: list[ToolCall] = []
        for raw_call in message.get("tool_calls") or []:
            function = raw_call.get("function", {})
            arguments_raw = function.get("arguments") or "{}"
            try:
                arguments = json.loads(arguments_raw)
                if not isinstance(arguments, dict):
                    arguments = {"value": arguments}
            except json.JSONDecodeError:
                LOGGER.warning("Model returned invalid tool arguments: %s", arguments_raw)
                arguments = {}
            tool_calls.append(
                ToolCall(
                    id=raw_call.get("id") or f"call_{len(tool_calls)}",
                    name=function.get("name", ""),
                    arguments=arguments,
                )
            )

        content = message.get("content")
        if isinstance(content, list):
            # Some servers return content as a list of content parts
            content = "".join(
                part.get("text", "") for part in content if isinstance(part, dict)
            )

        return ChatCompletion(
            content=content,
            tool_calls=tool_calls,
            finish_reason=choice.get("finish_reason"),
        )