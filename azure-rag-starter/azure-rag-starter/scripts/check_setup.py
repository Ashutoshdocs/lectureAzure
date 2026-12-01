"""Verify that .env, Azure AI Search and the chat deployment are reachable.

Run:  python scripts/check_setup.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import config as cfg  # noqa: E402

OK, FAIL, WARN = "✅", "❌", "⚠️ "
failures = 0


def check(label: str, fn):
    global failures
    try:
        detail = fn()
        print(f"{OK} {label}" + (f" — {detail}" if detail else ""))
    except Exception as exc:  # noqa: BLE001
        failures += 1
        print(f"{FAIL} {label}\n     {type(exc).__name__}: {exc}")


def env_vars():
    needed = ["AZURE_SEARCH_ENDPOINT", "AZURE_SEARCH_INDEX", "AZURE_OPENAI_ENDPOINT", "AZURE_OPENAI_CHAT_DEPLOYMENT"]
    if cfg.AUTH_MODE == "key":
        needed += ["AZURE_SEARCH_API_KEY", "AZURE_OPENAI_API_KEY"]
    import os
    missing = [n for n in needed if not os.getenv(n)]
    if missing:
        raise RuntimeError(f"missing: {', '.join(missing)}")
    return f"auth mode = {cfg.AUTH_MODE}"


def search_index():
    import rag_core
    count = rag_core.search_client().get_document_count()
    if count == 0:
        raise RuntimeError("index is empty — run the indexer (AI Search → Indexers → Run)")
    return f"{count} chunks in '{cfg.SEARCH_INDEX}'"


def hybrid_query():
    import rag_core
    hits = rag_core.retrieve("earned leave days", top_k=3)
    if not hits:
        raise RuntimeError("no results for a test query")
    return f"top hit from '{hits[0].title}'"


def chat_model():
    import rag_core
    r = rag_core.openai_client().chat.completions.create(
        model=cfg.AOAI_CHAT_DEPLOYMENT,
        messages=[{"role": "user", "content": "Reply with the single word: pong"}],
        max_tokens=5,
    )
    return f"deployment '{cfg.AOAI_CHAT_DEPLOYMENT}' replied: {r.choices[0].message.content!r}"


def agent_cfg():
    if not cfg.FOUNDRY_PROJECT_ENDPOINT:
        return "skipped (FOUNDRY_PROJECT_ENDPOINT not set — only needed for agent_chat.py)"
    return f"project endpoint set, agent = {cfg.FOUNDRY_AGENT_NAME}"


if __name__ == "__main__":
    print("Checking Azure RAG setup…\n")
    check("Environment variables", env_vars)
    check("Azure AI Search index", search_index)
    check("Hybrid query (vector via index vectorizer)", hybrid_query)
    check("Azure OpenAI chat deployment", chat_model)
    check("Foundry agent config", agent_cfg)
    print()
    if failures:
        print(f"{failures} check(s) failed. See docs/05_TROUBLESHOOTING.md")
        sys.exit(1)
    print("All good! Run:  streamlit run src/app.py")
