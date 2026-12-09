"""Minimal client for the local Ollama HTTP API (no extra SDK needed)."""
import json
from typing import Iterator

import requests

import config


class OllamaError(RuntimeError):
    pass


def _post(path: str, payload: dict, stream: bool = False, timeout: int = 600):
    url = f"{config.OLLAMA_URL}{path}"
    try:
        resp = requests.post(url, json=payload, stream=stream, timeout=timeout)
    except requests.ConnectionError as e:
        raise OllamaError(
            f"Cannot reach Ollama at {config.OLLAMA_URL}. "
            "Is it running? Open the Ollama app or run `ollama serve`."
        ) from e
    if not resp.ok:
        try:
            msg = resp.json().get("error", resp.text)
        except ValueError:
            msg = resp.text
        if "not found" in msg.lower():
            msg += f"  ->  run: ollama pull {payload.get('model')}"
        raise OllamaError(f"Ollama error ({resp.status_code}): {msg}")
    return resp


def _is_nomic(model: str) -> bool:
    return "nomic" in model.lower()


def embed(texts: list[str], is_query: bool = False, batch_size: int = 32) -> list[list[float]]:
    """Return one embedding vector per input text."""
    model = config.EMBED_MODEL
    if _is_nomic(model):  # nomic-embed-text works best with task prefixes
        prefix = "search_query: " if is_query else "search_document: "
        texts = [prefix + t for t in texts]
    vectors: list[list[float]] = []
    for i in range(0, len(texts), batch_size):
        batch = texts[i : i + batch_size]
        data = _post("/api/embed", {"model": model, "input": batch}).json()
        vectors.extend(data["embeddings"])
    return vectors


def chat_stream(messages: list[dict]) -> Iterator[str]:
    """Stream the assistant reply token by token."""
    payload = {
        "model": config.LLM_MODEL,
        "messages": messages,
        "stream": True,
        "options": {"temperature": config.TEMPERATURE, "num_ctx": config.NUM_CTX},
    }
    with _post("/api/chat", payload, stream=True) as resp:
        for line in resp.iter_lines():
            if not line:
                continue
            chunk = json.loads(line)
            if "error" in chunk:
                raise OllamaError(chunk["error"])
            token = chunk.get("message", {}).get("content", "")
            if token:
                yield token
            if chunk.get("done"):
                break


def check_status() -> tuple[bool, list[str]]:
    """Return (server_reachable, missing_models)."""
    try:
        resp = requests.get(f"{config.OLLAMA_URL}/api/tags", timeout=5)
        resp.raise_for_status()
    except requests.RequestException:
        return False, [config.LLM_MODEL, config.EMBED_MODEL]
    installed = {m["name"] for m in resp.json().get("models", [])}
    installed |= {n.split(":")[0] for n in installed if n.endswith(":latest")}
    missing = [m for m in (config.LLM_MODEL, config.EMBED_MODEL) if m not in installed]
    return True, missing
