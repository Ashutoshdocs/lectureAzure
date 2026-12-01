"""Central configuration. All values come from environment variables / .env."""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

# Load .env from the repo root (one level above src/)
load_dotenv(Path(__file__).resolve().parent.parent / ".env")


def _get(name: str, default: str | None = None, required: bool = False) -> str | None:
    value = os.getenv(name, default)
    if required and not value:
        raise RuntimeError(f"Missing required setting: {name}. Copy .env.example to .env and fill it in.")
    return value


def _bool(name: str, default: str = "false") -> bool:
    return (os.getenv(name, default) or "").strip().lower() in {"1", "true", "yes", "y"}


# ---- Auth -------------------------------------------------------------------
AUTH_MODE = (_get("AUTH_MODE", "entra") or "entra").lower()  # "entra" | "key"

# ---- Azure AI Search ----------------------------------------------------------
SEARCH_ENDPOINT = _get("AZURE_SEARCH_ENDPOINT")
SEARCH_INDEX = _get("AZURE_SEARCH_INDEX", "rag-docs-index")
SEARCH_API_KEY = _get("AZURE_SEARCH_API_KEY")
SEARCH_TOP_K = int(_get("SEARCH_TOP_K", "5") or 5)
SEARCH_USE_SEMANTIC = _bool("SEARCH_USE_SEMANTIC")
SEARCH_SEMANTIC_CONFIG = _get("SEARCH_SEMANTIC_CONFIG", f"{SEARCH_INDEX}-semantic-configuration")

# Field names created by the "Import data (new)" wizard (RAG scenario).
FIELD_KEY = _get("SEARCH_FIELD_KEY", "chunk_id")
FIELD_CONTENT = _get("SEARCH_FIELD_CONTENT", "chunk")
FIELD_TITLE = _get("SEARCH_FIELD_TITLE", "title")
FIELD_VECTOR = _get("SEARCH_FIELD_VECTOR", "text_vector")

# ---- Azure OpenAI (via Foundry resource) ---------------------------------------
AOAI_ENDPOINT = _get("AZURE_OPENAI_ENDPOINT")
AOAI_API_KEY = _get("AZURE_OPENAI_API_KEY")
AOAI_API_VERSION = _get("AZURE_OPENAI_API_VERSION", "2024-10-21")
AOAI_CHAT_DEPLOYMENT = _get("AZURE_OPENAI_CHAT_DEPLOYMENT", "gpt-4o-mini")
TEMPERATURE = float(_get("CHAT_TEMPERATURE", "0.2") or 0.2)

# ---- Foundry Agent ---------------------------------------------------------------
FOUNDRY_PROJECT_ENDPOINT = _get("FOUNDRY_PROJECT_ENDPOINT")
FOUNDRY_AGENT_NAME = _get("FOUNDRY_AGENT_NAME", "hr-policy-agent")

COGNITIVE_SCOPE = "https://cognitiveservices.azure.com/.default"
