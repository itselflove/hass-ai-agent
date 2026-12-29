"""The HASS AI Agent integration."""

from typing_extensions import TypeAlias
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady

from .const import DOMAIN, LOGGER
from .llm_client import HassAgentLLMClient

PLATFORMS = [Platform.CONVERSATION]

HassAgentConfigEntry: TypeAlias = ConfigEntry[HassAgentLLMClient]


async def async_setup_entry(hass: HomeAssistant, entry: HassAgentConfigEntry) -> bool:
    """Set up HASS AI Agent from a config entry."""
    client = HassAgentLLMClient(hass, dict(entry.data))

    # Verify the LLM server is reachable before setting up the agent.
    # On failure the entry is retried later by Home Assistant.
    try:
        await client.async_test_connection()
    except Exception as err:
        raise ConfigEntryNotReady(f"LLM server not reachable: {err}") from err

    entry.runtime_data = client

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    return True


async def async_unload_entry(hass: HomeAssistant, entry: HassAgentConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_migrate_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Migrate old entry versions."""
    if entry.version > 1:
        # Downgrade is not supported
        return False
    return True