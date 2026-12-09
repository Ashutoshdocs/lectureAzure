"""Ask questions about your documents from the terminal.

Examples:
    python chat.py                         # interactive chat
    python chat.py "What is the refund policy?"   # one-shot question
"""
import sys

import config
from rag import ollama_client as llm
from rag.pipeline import ask, format_source
from rag.store import VectorStore


def answer(question: str, store: VectorStore, history: list[dict]) -> str:
    stream, hits = ask(question, store, history)
    print("\nAssistant: ", end="", flush=True)
    reply = ""
    for token in stream:
        print(token, end="", flush=True)
        reply += token
    print()
    if hits:
        print("\nSources:")
        for i, h in enumerate(hits, start=1):
            print(f"  [{i}] {format_source(h)}")
    return reply


def main() -> int:
    ok, missing = llm.check_status()
    if not ok:
        print(f"ERROR: Ollama is not running at {config.OLLAMA_URL}. Start it, then retry.")
        return 1
    if missing:
        print("ERROR: missing model(s). Run:\n" + "\n".join(f"  ollama pull {m}" for m in missing))
        return 1

    store = VectorStore()
    if store.count() == 0:
        print("Your index is empty. Put files in ./documents and run:  python ingest.py")
        return 1

    try:
        if len(sys.argv) > 1:
            answer(" ".join(sys.argv[1:]), store, [])
            return 0

        print(f"Local RAG chat  |  LLM: {config.LLM_MODEL}  |  {store.count()} chunks indexed")
        print("Type your question. Commands: /clear (forget history), /exit\n")
        history: list[dict] = []
        while True:
            try:
                q = input("You: ").strip()
            except (EOFError, KeyboardInterrupt):
                print()
                break
            if not q:
                continue
            if q.lower() in {"/exit", "/quit", "exit", "quit"}:
                break
            if q.lower() == "/clear":
                history = []
                print("History cleared.\n")
                continue
            reply = answer(q, store, history)
            history += [{"role": "user", "content": q}, {"role": "assistant", "content": reply}]
            print()
    except llm.OllamaError as e:
        print(f"\nERROR: {e}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
