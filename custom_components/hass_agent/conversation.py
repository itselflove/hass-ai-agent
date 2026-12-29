"""The HASS AI Agent conversation platform."""

import json
from collections.abc import AsyncGenerator, Iterable
from typing import Any, Literal

from homeassistant.components import conversation
from homeassistant.const import CONF_LLM_HASS_API, CONF_PROMPT, MATCH_ALL
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr, llm
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import HassAgentConfigEntry
from .const import DOMAIN, LOGGER, MAX_TOOL_ITERATIONS
from .llm_client import ChatCompletion, HassAgentLLMClient

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: HassAgentConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the HASS AI Agent conversation entity."""
    async_add_entities([HassAgentConversationEntity(entry)])


def _format_tool(tool: llm.Tool) -> dict[str, Any]:
    """Format an HA LLM tool for the OpenAI chat completions API."""
    try:
        import probatio

        parameters = probatio.to_openapi(
            tool.parameters,
            custom_serializer=llm.selector_serializer,
            openapi_version="3.0",
        )
    except Exception:
        LOGGER.exception("Failed to convert parameters for tool %s", tool.name)
        parameters = {"type": "object", "properties": {}}

    return {
        "type": "function",
        "function": {
            "name": tool.name,
            "description": tool.description or tool.name,
            "parameters": parameters,
        },
    }


def _convert_content_to_messages(
    content: Iterable[conversation.Content],
) -> list[dict[str, Any]]:
    """Convert chat log content to OpenAI chat messages."""
    messages: list[dict[str, Any]] = []

    for item in content:
        if isinstance(item, conversation.ToolResultContent):
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": item.tool_call_id,
                    "content": json.dumps(
                        {"data": item.result.data, "error": item.result.error},
                        default=str,
                    ),
                }
            )
            continue

        if isinstance(item, conversation.AssistantContent):
            message: dict[str, Any] = {"role": "assistant"}
            if item.content:
                message["content"] = item.content
            if item.tool_calls:
                message["tool_calls"] = [
                    {
                        "id": tool_call.id,
                        "type": "function",
                        "function": {
                            "name": tool_call.tool_name,
                            "arguments": json.dumps(tool_call.tool_args, default=str),
                        },
                    }
                    for tool_call in item.tool_calls
                ]
            messages.append(message)
            continue

        if item.content:
            messages.append({"role": item.role, "content": item.content})

    return messages


async def _async_completion_to_deltas(
    completion: ChatCompletion,
) -> AsyncGenerator[
    conversation.AssistantContentDeltaDict | conversation.ToolResultContentDeltaDict,
    None,
]:
    """Convert a chat completion into chat log deltas."""
    if completion.tool_calls:
        yield {"role": "assistant"}
        yield {
            "tool_calls": [
                llm.ToolInput(
                    id=tool_call.id,
                    tool_name=tool_call.name,
                    tool_args=tool_call.arguments,
                )
                for tool_call in completion.tool_calls
            ]
        }
    else:
        yield {"role": "assistant"}
        yield {"content": completion.content or ""}


class HassAgentConversationEntity(
    conversation.ConversationEntity,
    conversation.AbstractConversationAgent,
):
    """HASS AI Agent conversation agent."""

    _attr_has_entity_name = True
    _attr_name = None
    _attr_supports_streaming = False

    def __init__(self, entry: HassAgentConfigEntry) -> None:
        """Initialize the agent."""
        self.entry = entry
        self.client: HassAgentLLMClient = entry.runtime_data
        self._attr_unique_id = entry.entry_id
        self._attr_device_info = dr.DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            manufacturer="HASS AI Agent",
            model=self.client.model,
            entry_type=dr.DeviceEntryType.SERVICE,
        )
        # Enable home-control tools when an LLM API is configured
        if self.entry.data.get(CONF_LLM_HASS_API):
            self._attr_supported_features = (
                conversation.ConversationEntityFeature.CONTROL
            )

    @property
    def supported_languages(self) -> list[str] | Literal["*"]:
        """Return supported languages."""
        return MATCH_ALL

    async def async_added_to_hass(self) -> None:
        """Register the agent when the entity is added."""
        await super().async_added_to_hass()
        conversation.async_set_agent(self.hass, self.entry, self)

    async def async_will_remove_from_hass(self) -> None:
        """Unregister the agent when the entity is removed."""
        conversation.async_unset_agent(self.hass, self.entry)
        await super().async_will_remove_from_hass()

    async def _async_handle_message(
        self,
        user_input: conversation.ConversationInput,
        chat_log: conversation.ChatLog,
    ) -> conversation.ConversationResult:
        """Process the user input and call the LLM."""
        options = self.entry.data

        try:
            await chat_log.async_provide_llm_data(
                user_input.as_llm_context(DOMAIN),
                options.get(CONF_LLM_HASS_API),
                options.get(CONF_PROMPT),
                user_input.extra_system_prompt,
            )
        except conversation.ConverseError as err:
            return err.as_conversation_result()

        await self._async_handle_chat_log(chat_log)

        return conversation.async_get_result_from_chat_log(user_input, chat_log)

    async def _async_handle_chat_log(self, chat_log: conversation.ChatLog) -> None:
        """Run the LLM loop until a final answer is produced."""
        tools: list[dict[str, Any]] = []
        if chat_log.llm_api:
            tools = [_format_tool(tool) for tool in chat_log.llm_api.tools]

        messages = _convert_content_to_messages(chat_log.content)

        # Prevent infinite tool-calling loops
        for _iteration in range(MAX_TOOL_ITERATIONS):
            try:
                completion = await self.client.async_chat(messages, tools=tools)
            except HomeAssistantError:
                raise
            except Exception as err:
                raise HomeAssistantError(
                    f"Unexpected error calling the LLM: {err}"
                ) from err

            content_stream = chat_log.async_add_delta_content_stream(
                self.entity_id,
                _async_completion_to_deltas(completion),
            )
            messages.extend(
                _convert_content_to_messages(
                    [content async for content in content_stream]
                )
            )

            if not chat_log.unresponded_tool_results:
                break
        else:
            LOGGER.warning(
                "Reached max tool iterations (%s) without a final answer",
                MAX_TOOL_ITERATIONS,
            )