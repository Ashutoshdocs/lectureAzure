"""Index your documents into the local vector database.

Examples:
    python ingest.py                     # index everything in ./documents
    python ingest.py ~/Papers notes.pdf  # index other folders/files
    python ingest.py --force             # re-embed everything
    python ingest.py --reset             # wipe the database first
    python ingest.py --list              # show what is indexed
"""
import argparse
import sys
import time
from pathlib import Path

import config
from rag import ollama_client as llm
from rag.pipeline import ingest, prune_missing
from rag.store import VectorStore


def main() -> int:
    ap = argparse.ArgumentParser(description="Index documents for local RAG.")
    ap.add_argument("paths", nargs="*", type=Path, help=f"files/folders (default: {config.DOCS_DIR})")
    ap.add_argument("--force", action="store_true", help="re-index files even if unchanged")
    ap.add_argument("--reset", action="store_true", help="delete the whole index first")
    ap.add_argument("--prune", action="store_true", help="remove entries for deleted files")
    ap.add_argument("--list", action="store_true", help="list indexed files and exit")
    args = ap.parse_args()

    store = VectorStore()

    if args.list:
        sources = store.sources()
        if not sources:
            print("Index is empty.")
        for src, n in sorted(sources.items()):
            print(f"{n:6d} chunks  {src}")
        print(f"\nTotal: {store.count()} chunks in {len(sources)} files")
        return 0

    ok, missing = llm.check_status()
    if not ok:
        print(f"ERROR: Ollama is not running at {config.OLLAMA_URL}. Start it, then retry.")
        return 1
    if config.EMBED_MODEL in missing:
        print(f"ERROR: embedding model missing. Run:  ollama pull {config.EMBED_MODEL}")
        return 1

    if args.reset:
        store.reset()
        print("Index reset.")
    if args.prune:
        prune_missing(store)

    paths = args.paths or [config.DOCS_DIR]
    config.DOCS_DIR.mkdir(parents=True, exist_ok=True)
    print(f"Indexing {', '.join(str(p) for p in paths)} with '{config.EMBED_MODEL}' ...")
    t0 = time.time()
    try:
        s = ingest(paths, store, force=args.force)
    except llm.OllamaError as e:
        print(f"ERROR: {e}")
        return 1
    print(
        f"\nDone in {time.time() - t0:.1f}s: {s['indexed']} indexed, {s['skipped']} unchanged, "
        f"{s['failed']} failed, {s['chunks']} new chunks. Total in DB: {store.count()} chunks."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
