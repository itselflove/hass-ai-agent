# HASS AI Agent

A Home Assistant custom integration that connects any OpenAI-compatible language
model server (local or external) as a native conversation agent for home control.

Default configuration targets a local **Strata** model server
(`qwen4-35b-a3b-ultra`), but works with any OpenAI-compatible API:
LM Studio, Ollama, vLLM, llama.cpp server, OpenAI, OpenRouter, and more.

## Features

- **Native conversation agent** — shows up in Assist (chat and voice)
- **OpenAI-compatible API** — point it at any `/v1/chat/completions` endpoint
- **Home control tools** — uses Home Assistant's built-in LLM APIs:
  - **Assist** — device and entity control tools
  - **Home Assistant** — full service access, templates, entity search
- **Tool calling loop** — the agent can call multiple tools per request
- **Conversation history** — full chat log with context between messages
- **Local or cloud models** — run fully offline with a local server

## Requirements

- Home Assistant **2026.12.0** or newer
- An OpenAI-compatible model server

> **Note for Docker/container users:** Home Assistant runs in its own network
> namespace, so `localhost` inside the container is not your host machine.
> Use the host's LAN IP (e.g. `http://192.168.31.116:8080/v1`) as the base URL.
>
> If your model server binds to `127.0.0.1` only (Strata default), container
> traffic on the LAN IP will not reach it. On macOS the integration's README
> documents a one-time `pf` forward: `en0:8080 -> 127.0.0.1:8080` (see
> [LAN access from Home Assistant](#lan-access-from-home-assistant-macos)).

## Installation

### Via Marketplace / HACS (recommended)

1. In Home Assistant, open **HACS** → **Integrations**.
2. Click the **three dots** (⋮) in the top right → **Custom repositories**.
3. Repository URL: `https://github.com/itselflove/hass-ai-agent`,
   category: **Integration** → **Add**.
4. Back in Integrations, search for **HASS AI Agent** → **Install**.
5. **Restart Home Assistant** when prompted.

### Manual

1. Copy `custom_components/hass_agent` to your Home Assistant
   `config/custom_components/` directory.
2. Restart Home Assistant.

## Configuration

1. Go to **Settings → Devices & services → Add Integration**.
2. Search for **HASS AI Agent**.
3. The form is pre-filled for a local Strata server; adjust as needed:

| Field | Description | Default |
|---|---|---|
| Name | Friendly name for the agent | HASS AI Agent |
| Base URL | OpenAI-compatible endpoint | `http://192.168.31.116:8080/v1` |
| API key | Optional, for servers requiring auth | *(empty)* |
| Model | Model ID on the server | `qwen4-35b-a3b-ultra` |
| Temperature | Sampling temperature | 0.7 |
| Max tokens | Maximum response length | 4096 |
| Timeout | Request timeout in seconds | 120 |
| Instructions | System prompt (Jinja2 supported) | HA voice assistant prompt |
| Home Assistant APIs | Tools for home control | Assist |

4. Click **Submit** — the integration verifies the connection immediately.

## Usage

After setup, the agent appears as a conversation entity
(`conversation.hass_ai_agent`). Select it in:

- **Assist** (voice assistant / chat UI)
- Any dashboard conversation card
- Automations via the `conversation.process` service

Example commands:

- "Turn on the living room light"
- "What's the temperature in the bedroom?"
- "Run the goodnight script"

### Verify from Home Assistant (REST)

Once installed and configured, the end-to-end chain (HA → LAN IP → model
server → HA tools) can be checked with one request:

```bash
curl -s -X POST http://192.168.31.61:8123/api/conversation/process \
  -H "Authorization: Bearer <HA long-lived access token>" \
  -H "Content-Type: application/json" \
  -d '{"text": "какая температура в доме?", "language": "ru"}'
```

The spoken answer is in
`response["response"]["speech"]["plain"]["speech"]`.

## LAN access from Home Assistant (macOS)

The default Strata server binds to `127.0.0.1:8080` only. Home Assistant in
Docker cannot reach that address. A `pf` forward on the Mac redirects LAN
traffic on port 8080 to Strata:

```bash
# One-time (does not survive reboot):
sudo pfctl -e 2>/dev/null
echo 'rdr pass on en0 inet proto tcp from any to any port 8080 -> 127.0.0.1 port 8080' | sudo pfctl -f -

# Persistent /etc/pf.anchors/com.hassagent + anchor reference in /etc/pf.conf
# + a LaunchDaemon /Library/LaunchDaemons/com.hassagent.pfproxy.plist reloading
# the anchor at boot (see the hass-agent setup notes in the project README).
```

## Troubleshooting

- **"Failed to connect to the LLM server"** — verify the base URL is reachable
  from the Home Assistant machine/container (try
  `curl http://<ip>:<port>/v1/models` from the HA host).
- **Model doesn't control devices** — make sure a Home Assistant API
  (Assist or Home Assistant) is selected in the integration config.
- **Tool calls fail silently** — check Home Assistant logs for
  `custom_components.hass_agent` entries; some small models produce malformed
  tool arguments and the integration will retry without them.
- **LAN IP works locally but not from HA** — confirm the `pf` forward is
  loaded (`sudo pfctl -s nat | grep hassagent`) and Strata is running.

## License

MIT