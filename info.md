## HASS AI Agent

Connect any OpenAI-compatible language model server (local or cloud) to Home
Assistant as a native conversation agent.

- Works with Strata, LM Studio, Ollama, vLLM, llama.cpp, OpenAI, OpenRouter…
- Home control via built-in Assist / Home Assistant LLM APIs (tool calling)
- Full conversation history in Assist

**Default:** local Strata server at `http://192.168.31.116:8080/v1`
(model `qwen4-35b-a3b-ultra`). Configure the URL, key, and model in the UI.

Requires Home Assistant 2026.12 or newer.