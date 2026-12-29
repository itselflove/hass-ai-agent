"""Config flow for the HASS AI Agent integration."""

from typing import Any

import probatio

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.config_entries import config_entry_flow
from homeassistant.const import (
    CONF_API_KEY,
    CONF_LLM_HASS_API,
    CONF_MAX_TOKENS,
    CONF_MODEL,
    CONF_NAME,
    CONF_PROMPT,
    CONF_TIMEOUT,
)
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import llm
from homeassistant.helpers.selector import (
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TemplateSelector,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .const import (
    CONF_BASE_URL,
    CONF_TEMPERATURE,
    DEFAULT_BASE_URL,
    DEFAULT_LLM_HASS_API,
    DEFAULT_MAX_TOKENS,
    DEFAULT_MODEL,
    DEFAULT_NAME,
    DEFAULT_TEMPERATURE,
    DEFAULT_TIMEOUT,
    DOMAIN,
    LOGGER,
)
from .llm_client import HassAgentLLMClient


async def _validate_input(hass: HomeAssistant, data: dict[str, Any]) -> None:
    """Validate that we can connect to the LLM server."""
    client = HassAgentLLMClient(hass, data)
    await client.async_test_connection()


@config_entry_flow.register_flow_handler(DOMAIN)
class HassAgentConfigFlow(ConfigFlow):
    """Handle a config flow for HASS AI Agent."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the initial step."""
        errors: dict[str, str] = {}

        if user_input is not None:
            # Deduplicate entries for the same server + model
            await self.async_set_unique_id(
                f"{user_input[CONF_BASE_URL]}|{user_input[CONF_MODEL]}"
            )
            self._abort_if_unique_id_configured()

            try:
                await _validate_input(self.hass, user_input)
            except HomeAssistantError as err:
                LOGGER.error("Could not connect to LLM server: %s", err)
                errors["base"] = "cannot_connect"
            except Exception:
                LOGGER.exception("Unexpected error validating LLM server")
                errors["base"] = "unknown"
            else:
                # Apply defaults for optional fields
                data = {
                    CONF_NAME: user_input.get(CONF_NAME) or DEFAULT_NAME,
                    CONF_BASE_URL: user_input[CONF_BASE_URL],
                    CONF_MODEL: user_input[CONF_MODEL],
                    CONF_TEMPERATURE: user_input.get(
                        CONF_TEMPERATURE, DEFAULT_TEMPERATURE
                    ),
                    CONF_MAX_TOKENS: user_input.get(CONF_MAX_TOKENS, DEFAULT_MAX_TOKENS),
                    CONF_TIMEOUT: user_input.get(CONF_TIMEOUT, DEFAULT_TIMEOUT),
                }
                if api_key := user_input.get(CONF_API_KEY):
                    data[CONF_API_KEY] = api_key
                if prompt := user_input.get(CONF_PROMPT):
                    data[CONF_PROMPT] = prompt
                if llm_apis := user_input.get(CONF_LLM_HASS_API):
                    data[CONF_LLM_HASS_API] = llm_apis
                else:
                    data[CONF_LLM_HASS_API] = [DEFAULT_LLM_HASS_API]

                return self.async_create_entry(title=data[CONF_NAME], data=data)

        return self.async_show_form(
            step_id="user",
            data_schema=self._build_schema(user_input),
            errors=errors,
        )

    def _build_schema(self, user_input: dict[str, Any] | None) -> probatio.Schema:
        """Build the config form schema with available LLM APIs."""
        hass_apis = [
            SelectOptionDict(label=api.name, value=api.id)
            for api in llm.async_get_apis(self.hass)
        ]

        current = user_input or {}

        return probatio.Schema(
            {
                probatio.Optional(CONF_NAME, default=DEFAULT_NAME): str,
                probatio.Required(
                    CONF_BASE_URL, default=current.get(CONF_BASE_URL, DEFAULT_BASE_URL)
                ): str,
                probatio.Optional(probatio.Secret(CONF_API_KEY)): TextSelector(
                    TextSelectorConfig(type=TextSelectorType.PASSWORD)
                ),
                probatio.Required(
                    CONF_MODEL, default=current.get(CONF_MODEL, DEFAULT_MODEL)
                ): str,
                probatio.Optional(
                    CONF_TEMPERATURE,
                    default=current.get(CONF_TEMPERATURE, DEFAULT_TEMPERATURE),
                ): NumberSelector(
                    NumberSelectorConfig(min=0, max=2, step=0.05)
                ),
                probatio.Optional(
                    CONF_MAX_TOKENS,
                    default=current.get(CONF_MAX_TOKENS, DEFAULT_MAX_TOKENS),
                ): NumberSelector(
                    NumberSelectorConfig(
                        min=256, max=262144, step=256, mode=NumberSelectorMode.BOX
                    )
                ),
                probatio.Optional(
                    CONF_TIMEOUT,
                    default=current.get(CONF_TIMEOUT, DEFAULT_TIMEOUT),
                ): NumberSelector(
                    NumberSelectorConfig(
                        min=10, max=600, step=10, mode=NumberSelectorMode.BOX
                    )
                ),
                probatio.Optional(
                    CONF_PROMPT,
                    description={
                        "suggested_value": current.get(
                            CONF_PROMPT, llm.DEFAULT_INSTRUCTIONS_PROMPT
                        )
                    },
                ): TemplateSelector(),
                probatio.Optional(CONF_LLM_HASS_API): SelectSelector(
                    SelectSelectorConfig(
                        options=hass_apis,
                        multiple=True,
                        mode=SelectSelectorMode.LIST,
                    )
                ),
            }
        )