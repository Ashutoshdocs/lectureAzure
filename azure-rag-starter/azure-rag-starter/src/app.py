"""Streamlit chat UI for the Azure RAG starter.

Run:  streamlit run src/app.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent))  # allow "import config"

import config as cfg  # noqa: E402
import rag_core  # noqa: E402

st.set_page_config(page_title="Azure RAG Chat", page_icon="🔎", layout="wide")

# ----------------------------------------------------------------- sidebar ----
with st.sidebar:
    st.header("⚙️ Settings")
    st.caption(f"Auth mode: **{cfg.AUTH_MODE}**")
    st.caption(f"Index: **{cfg.SEARCH_INDEX}**")
    st.caption(f"Chat model: **{cfg.AOAI_CHAT_DEPLOYMENT}**")
    cfg.SEARCH_TOP_K = st.slider("Chunks to retrieve (top-k)", 1, 10, cfg.SEARCH_TOP_K)
    show_debug = st.toggle("Show search query & scores", value=False)
    if st.button("🧹 Clear chat"):
        st.session_state.messages = []
        st.rerun()

    st.divider()
    st.markdown("**Try asking:**")
    examples = [
        "How many days of earned leave do I get?",
        "What is the WFH internet reimbursement limit?",
        "I'm a G4 manager going to Mumbai. What's my hotel limit?",
        "I lost my laptop. What should I do?",
    ]
    for ex in examples:
        if st.button(ex, use_container_width=True):
            st.session_state.pending = ex

st.title("🔎 Chat with your documents")
st.caption("Azure AI Search (hybrid retrieval) + Azure OpenAI · answers are grounded in the indexed documents")

if "messages" not in st.session_state:
    st.session_state.messages = []

# Replay history
for m in st.session_state.messages:
    with st.chat_message(m["role"]):
        st.markdown(m["content"])
        if m.get("sources"):
            with st.expander(f"📚 Sources ({len(m['sources'])})"):
                for s in m["sources"]:
                    st.markdown(f"**[{s['id']}] {s['title']}**")
                    st.caption(s["content"][:600] + ("…" if len(s["content"]) > 600 else ""))

prompt = st.chat_input("Ask a question about the documents…")
if st.session_state.get("pending"):
    prompt = st.session_state.pop("pending")

if prompt:
    history = [{"role": m["role"], "content": m["content"]} for m in st.session_state.messages]
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        try:
            with st.spinner("Searching…"):
                tokens, sources, search_query = rag_core.answer_stream(prompt, history)
            full = st.write_stream(tokens)
            if show_debug:
                st.caption(f"Search query used: `{search_query}`")
            src_dicts = [s.__dict__ for s in sources]
            if sources:
                with st.expander(f"📚 Sources ({len(sources)})"):
                    for s in sources:
                        score = f" · score {s.score:.3f}" if (show_debug and s.score is not None) else ""
                        st.markdown(f"**[{s.id}] {s.title}**{score}")
                        st.caption(s.content[:600] + ("…" if len(s.content) > 600 else ""))
            st.session_state.messages.append({"role": "assistant", "content": full, "sources": src_dicts})
        except Exception as exc:  # show a helpful error instead of a stack trace
            st.error(f"Something went wrong: {exc}")
            st.info("Run `python scripts/check_setup.py` and see docs/05_TROUBLESHOOTING.md.")
