"""Web UI for the local RAG system.  Run:  streamlit run app.py"""
import streamlit as st

import config
from rag import ollama_client as llm
from rag.pipeline import ask, format_source, ingest, prune_missing
from rag.store import VectorStore

st.set_page_config(page_title="Local RAG", page_icon="📚", layout="wide")


@st.cache_resource
def get_store() -> VectorStore:
    return VectorStore()


store = get_store()

# ------------------------------------------------------------------ sidebar
with st.sidebar:
    st.title("📚 Local RAG")
    ok, missing = llm.check_status()
    if not ok:
        st.error(f"Ollama is not running at {config.OLLAMA_URL}. Start it and refresh.")
    elif missing:
        st.warning("Missing models. Run in a terminal:\n\n" + "\n".join(f"`ollama pull {m}`" for m in missing))
    else:
        st.success(f"Ollama ready · {config.LLM_MODEL}")

    st.caption(f"{store.count()} chunks indexed · embeddings: {config.EMBED_MODEL}")

    st.subheader("Add documents")
    uploads = st.file_uploader(
        "PDF, DOCX, TXT, MD, CSV, HTML",
        type=[e.lstrip(".") for e in config.SUPPORTED_EXTENSIONS],
        accept_multiple_files=True,
    )
    if st.button("Index uploaded files", disabled=not uploads, use_container_width=True):
        config.DOCS_DIR.mkdir(parents=True, exist_ok=True)
        saved = []
        for f in uploads:
            dest = config.DOCS_DIR / f.name
            dest.write_bytes(f.getbuffer())
            saved.append(dest)
        with st.status("Indexing…", expanded=True) as status:
            try:
                s = ingest(saved, store, log=st.write)
                status.update(label=f"Indexed {s['indexed']} file(s), {s['chunks']} chunks", state="complete")
            except llm.OllamaError as e:
                status.update(label=str(e), state="error")

    if st.button(f"Re-scan `{config.DOCS_DIR.name}/` folder", use_container_width=True):
        with st.status("Scanning…", expanded=True) as status:
            try:
                prune_missing(store, log=st.write)
                s = ingest([config.DOCS_DIR], store, log=st.write)
                status.update(
                    label=f"{s['indexed']} indexed · {s['skipped']} unchanged · {s['failed']} failed",
                    state="complete",
                )
            except llm.OllamaError as e:
                status.update(label=str(e), state="error")

    with st.expander("Indexed files"):
        sources = store.sources()
        if not sources:
            st.write("Nothing indexed yet.")
        for src, n in sorted(sources.items()):
            st.write(f"• {src.replace(chr(92), '/').split('/')[-1]} — {n} chunks")

    top_k = st.slider("Chunks to retrieve", 1, 10, config.TOP_K)
    col1, col2 = st.columns(2)
    if col1.button("Clear chat", use_container_width=True):
        st.session_state.messages = []
        st.rerun()
    if col2.button("Reset index", use_container_width=True):
        store.reset()
        st.rerun()

# ------------------------------------------------------------------ chat
st.header("Chat with your documents")
st.caption("Everything runs on your machine. Nothing leaves your laptop.")

if "messages" not in st.session_state:
    st.session_state.messages = []

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg.get("sources"):
            with st.expander("Sources"):
                for i, (label, text) in enumerate(msg["sources"], start=1):
                    st.markdown(f"**[{i}] {label}**")
                    st.text(text[:600] + ("…" if len(text) > 600 else ""))

if question := st.chat_input("Ask a question about your documents…"):
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)

    history = [{"role": m["role"], "content": m["content"]} for m in st.session_state.messages[:-1]]
    with st.chat_message("assistant"):
        try:
            with st.spinner("Searching your documents…"):
                stream, hits = ask(question, store, history, k=top_k)
            reply = st.write_stream(stream)
            sources = [(format_source(h), h["text"]) for h in hits]
            if sources:
                with st.expander("Sources"):
                    for i, (label, text) in enumerate(sources, start=1):
                        st.markdown(f"**[{i}] {label}**")
                        st.text(text[:600] + ("…" if len(text) > 600 else ""))
        except llm.OllamaError as e:
            reply, sources = f"⚠️ {e}", []
            st.error(reply)
    st.session_state.messages.append({"role": "assistant", "content": reply, "sources": sources})
