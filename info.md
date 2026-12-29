## HASS AI Agent

Connect any OpenAI-compatible language model server (local or cloud) to Home
Assistant as a native conversation agent for home control.

- Works with Strata, LM Studio, Ollama, vLLM, llama.cpp, OpenAI, OpenRouter…
- Home control via built-in Assist / Home Assistant LLM APIs (tool calling)
- Full conversation history in Assist; configurable temperature, max tokens,
  timeout, and Jinja2 system prompt
- Zero extra dependencies (uses Home Assistant's shared HTTP client)

**Default:** local Strata server at `http://192.168.31.116:8080/v1`
(model `qwen4-35b-a3b-ultra`). Configure the URL, key, and model in the UI.

> Docker/container users: use the host LAN IP, not `localhost`. If the model
> server binds to `127.0.0.1` only, a macOS `pf` forward (`en0:8080 ->
> 127.0.0.1:8080`) is required for the Home Assistant container to reach it.

Install via HACS: **Integrations → ⋮ → Custom repositories →
`https://github.com/itselflove/hass-ai-agent` (Integration) → Install →
Restart → Settings → Devices & services → Add integration → HASS AI Agent**.

Requires Home Assistant 2026.12 or newer.