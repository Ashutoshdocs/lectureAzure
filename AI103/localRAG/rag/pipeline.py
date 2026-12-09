"""Ingestion (files -> chunks -> embeddings -> store) and question answering
(question -> retrieve -> prompt -> local LLM)."""
import hashlib
from pathlib import Path
from typing import Callable, Iterator

import config
from rag import ollama_client as llm
from rag.chunker import split_text
from rag.loaders import load_file
from rag.store import VectorStore

SYSTEM_PROMPT = """You are a helpful assistant that answers questions using ONLY the context provided from the user's documents.

Rules:
- Base your answer strictly on the context. If the context does not contain the answer, say "I couldn't find that in your documents." and do not make things up.
- Cite the sources you used with their bracket numbers, e.g. [1] or [2][3].
- Be concise and clear. Use bullet points when listing several items."""


# ---------------------------------------------------------------- ingestion
def collect_files(paths: list[Path]) -> list[Path]:
    files = []
    for p in paths:
        p = Path(p)
        if p.is_dir():
            files += [f for f in sorted(p.rglob("*")) if f.is_file()]
        elif p.is_file():
            files.append(p)
    return [
        f for f in files
        if f.suffix.lower() in config.SUPPORTED_EXTENSIONS and not f.name.startswith((".", "~$"))
    ]


def _file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def ingest(
    paths: list[Path],
    store: VectorStore,
    force: bool = False,
    log: Callable[[str], None] = print,
) -> dict:
    stats = {"indexed": 0, "skipped": 0, "failed": 0, "chunks": 0}
    files = collect_files(paths)
    if not files:
        log("No supported files found.")
        return stats

    for path in files:
        source = str(path.resolve())
        try:
            fhash = _file_hash(path)
            if not force and store.indexed_hash(source) == fhash:
                log(f"  = {path.name} (unchanged, skipped)")
                stats["skipped"] += 1
                continue

            docs, metas = [], []
            for text, extra in load_file(path):
                for piece in split_text(text, config.CHUNK_SIZE, config.CHUNK_OVERLAP):
                    docs.append(piece)
                    metas.append({"source": source, "filename": path.name, "file_hash": fhash, **extra})
            if not docs:
                log(f"  ! {path.name}: no text found (scanned PDF/image? needs OCR)")
                stats["failed"] += 1
                continue

            vectors = llm.embed(docs)
            ids = [f"{fhash[:16]}-{i}" for i in range(len(docs))]
            for i, m in enumerate(metas):
                m["chunk"] = i
            store.delete_source(source)  # replace any older version of this file
            store.add(ids, docs, vectors, metas)
            log(f"  + {path.name}: {len(docs)} chunks")
            stats["indexed"] += 1
            stats["chunks"] += len(docs)
        except llm.OllamaError:
            raise  # server/model problems affect every file: stop and report
        except Exception as e:  # a single bad file should not stop the run
            log(f"  ! {path.name}: {e}")
            stats["failed"] += 1
    return stats


def prune_missing(store: VectorStore, log: Callable[[str], None] = print) -> int:
    """Remove chunks whose source file no longer exists on disk."""
    removed = 0
    for source in store.sources():
        if not Path(source).exists():
            store.delete_source(source)
            log(f"  - removed {Path(source).name} (file deleted)")
            removed += 1
    return removed


# ---------------------------------------------------------------- querying
def retrieve(question: str, store: VectorStore, k: int = config.TOP_K) -> list[dict]:
    [vector] = llm.embed([question], is_query=True)
    return store.query(vector, k)


def _format_context(hits: list[dict]) -> str:
    blocks = []
    for i, h in enumerate(hits, start=1):
        m = h["meta"]
        where = m["filename"] + (f", page {m['page']}" if "page" in m else "")
        blocks.append(f"[{i}] ({where})\n{h['text']}")
    return "\n\n---\n\n".join(blocks)


def build_messages(question: str, hits: list[dict], history: list[dict] | None = None) -> list[dict]:
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    if history:
        messages += history[-2 * config.HISTORY_TURNS :]
    context = _format_context(hits) if hits else "(no relevant documents found)"
    messages.append({"role": "user", "content": f"Context:\n{context}\n\nQuestion: {question}"})
    return messages


def ask(
    question: str, store: VectorStore, history: list[dict] | None = None, k: int = config.TOP_K
) -> tuple[Iterator[str], list[dict]]:
    """Return (token_stream, retrieved_chunks)."""
    hits = retrieve(question, store, k)
    if not hits:
        def empty():
            yield "Your knowledge base is empty. Add files to the `documents/` folder and run `python ingest.py`."
        return empty(), []
    return llm.chat_stream(build_messages(question, hits, history)), hits


def format_source(hit: dict) -> str:
    m = hit["meta"]
    page = f" p.{m['page']}" if "page" in m else ""
    return f"{m['filename']}{page} (score {hit['score']})"
