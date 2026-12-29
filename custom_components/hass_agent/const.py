"""Constants for the HASS AI Agent integration."""

from logging import Logger, getLogger

from homeassistant.const import (
    CONF_API_KEY,
    CONF_LLM_HASS_API,
    CONF_MODEL,
    CONF_PROMPT,
    CONF_TIMEOUT,
)

DOMAIN = "hass_agent"

LOGGER: Logger = getLogger(__package__)

# Config keys (re-exported from homeassistant.const for convenience):
# CONF_API_KEY, CONF_MODEL, CONF_TIMEOUT, CONF_PROMPT, CONF_LLM_HASS_API
CONF_BASE_URL = "base_url"
CONF_TEMPERATURE = "temperature"
CONF_MAX_TOKENS = "max_tokens"

# Defaults
DEFAULT_NAME = "HASS AI Agent"
DEFAULT_BASE_URL = "http://192.168.31.116:8080/v1"
DEFAULT_MODEL = "qwen4-35b-a3b-ultra"
DEFAULT_TEMPERATURE = 0.7
DEFAULT_MAX_TOKENS = 4096
DEFAULT_TIMEOUT = 120
DEFAULT_LLM_HASS_API = "assist"

# Max number of back and forth with the LLM to generate a response
MAX_TOOL_ITERATIONS = 10

__all__ = [
    "CONF_API_KEY",
    "CONF_BASE_URL",
    "CONF_LLM_HASS_API",
    "CONF_MAX_TOKENS",
    "CONF_MODEL",
    "CONF_PROMPT",
    "CONF_TEMPERATURE",
    "CONF_TIMEOUT",
    "DEFAULT_BASE_URL",
    "DEFAULT_LLM_HASS_API",
    "DEFAULT_MAX_TOKENS",
    "DEFAULT_MODEL",
    "DEFAULT_NAME",
    "DEFAULT_TEMPERATURE",
    "DEFAULT_TIMEOUT",
    "DOMAIN",
    "LOGGER",
    "MAX_TOOL_ITERATIONS",
]