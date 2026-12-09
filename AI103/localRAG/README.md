# 📚 Local RAG — Chat with your documents, 100% offline, ₹0 / $0

A complete Retrieval-Augmented Generation (RAG) system that runs entirely on your laptop.
Drop in PDFs, Word docs, notes or CSVs, then ask questions. The answers cite the exact file
(and PDF page) they came from.

- **Zero cost**: no API keys, no cloud, no subscriptions.
- **Private**: your documents never leave your machine. Telemetry is disabled.
- **Works offline** once the models are downloaded.
- **Two interfaces**: a web UI (Streamlit) and a terminal chat.

---

## How it works

```
             INGEST (python ingest.py)                         ASK (app.py / chat.py)
 ┌───────────┐   ┌─────────┐   ┌──────────────┐        ┌──────────┐   ┌──────────────┐
 │ documents │ → │ chunker │ → │  embeddings  │        │ question │ → │  embedding   │
 │ pdf/docx/ │   │ ~1000   │   │ nomic-embed- │        └──────────┘   └──────┬───────┘
 │ md/txt/csv│   │ chars   │   │ text (Ollama)│                              ▼
 └───────────┘   └─────────┘   └──────┬───────┘                     ┌─────────────────┐
                                      ▼                             │ top-K similar   │
                              ┌──────────────┐   similarity search  │ chunks          │
                              │  ChromaDB    │ ◄─────────────────── └────────┬────────┘
                              │ (./chroma_db)│                               ▼
                              └──────────────┘                ┌───────────────────────────┐
                                                              │ LLM (llama3.2 via Ollama) │
                                                              │ answers + cites [1][2]    │
                                                              └───────────────────────────┘
```

| Component   | Tool                                   | Cost |
|-------------|----------------------------------------|------|
| LLM         | [Ollama](https://ollama.com) + `llama3.2:3b` | Free |
| Embeddings  | Ollama + `nomic-embed-text`            | Free |
| Vector DB   | [ChromaDB](https://www.trychroma.com) (stored on disk) | Free |
| UI          | [Streamlit](https://streamlit.io)      | Free |

---

## Requirements

| | Minimum | Recommended |
|---|---|---|
| RAM | 8 GB | 16 GB |
| Disk | ~4 GB free | 10 GB |
| OS | Windows 10+, macOS 12+, Linux | |
| Python | 3.10+ | 3.11 / 3.12 |
| GPU | Not required (runs on CPU) | Apple Silicon / NVIDIA makes it faster |

---

## Quick start (about 10 minutes, mostly download time)

### 1. Install Ollama
- **Windows / macOS:** download and install from https://ollama.com/download, then open the app.
- **Linux:** `curl -fsSL https://ollama.com/install.sh | sh`

### 2. Run the setup script

**macOS / Linux**
```bash
cd local-rag
bash setup.sh
```

**Windows** (Command Prompt)
```bat
cd local-rag
setup.bat
```

The script creates a virtual environment, installs the Python packages, and downloads
both models (about 2.3 GB, one time only).

<details>
<summary>Prefer to do it by hand?</summary>

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
ollama pull nomic-embed-text
ollama pull llama3.2:3b
cp .env.example .env             # Windows: copy .env.example .env
```
</details>

### 3. Add your documents
Copy files into the `documents/` folder (subfolders are fine). A sample handbook is
included so you can try it right away.

Supported: `.pdf` `.docx` `.txt` `.md` `.csv` `.html`

### 4. Index them
```bash
python ingest.py
```

### 5. Ask questions

**Web UI** (opens http://localhost:8501):
```bash
streamlit run app.py
```

**Or the terminal:**
```bash
python chat.py                               # interactive
python chat.py "How many days of annual leave do I get?"   # one-shot
```

> Remember to activate the virtual environment first in every new terminal:
> `source .venv/bin/activate` (macOS/Linux) or `.venv\Scripts\activate` (Windows).

---

## Using the web UI

- **Upload files** in the sidebar, then click **Index uploaded files**. They are saved into `documents/`.
- **Re-scan folder** picks up new or changed files in `documents/` and removes deleted ones.
- **Chunks to retrieve** controls how much context goes to the LLM (more context is slower but more thorough).
- Expand **Sources** under any answer to see the exact passages used.
- **Reset index** wipes the vector database (your files are not touched).

## `ingest.py` options

| Command | What it does |
|---|---|
| `python ingest.py` | Index `./documents`. Unchanged files are skipped automatically. |
| `python ingest.py path/to/folder file.pdf` | Index other folders or files. |
| `python ingest.py --force` | Re-embed everything, even unchanged files. |
| `python ingest.py --prune` | Remove index entries for files you deleted. |
| `python ingest.py --reset` | Delete the whole index, then re-index. |
| `python ingest.py --list` | Show indexed files and chunk counts. |

In `chat.py`, type `/clear` to forget the conversation history and `/exit` to quit.

---

## Configuration

Edit `.env` (created from `.env.example` by the setup script):

| Variable | Default | Notes |
|---|---|---|
| `LLM_MODEL` | `llama3.2:3b` | Any chat model from https://ollama.com/library |
| `EMBED_MODEL` | `nomic-embed-text` | If you change it, run `python ingest.py --reset` |
| `CHUNK_SIZE` | `1000` | Characters per chunk |
| `CHUNK_OVERLAP` | `200` | Characters shared between neighbouring chunks |
| `TOP_K` | `4` | Chunks sent to the LLM per question |
| `NUM_CTX` | `4096` | LLM context window; raise it if you raise `TOP_K` a lot |
| `TEMPERATURE` | `0.1` | Low means more factual and less creative |
| `DOCS_DIR` / `DB_DIR` | `./documents` / `./chroma_db` | Where files and the index live |

### Picking a model for your laptop

| Laptop RAM | Suggested `LLM_MODEL` | Notes |
|---|---|---|
| 8 GB | `llama3.2:3b` (default), `qwen2.5:3b` | Fast and decent quality |
| 8 GB, very old | `llama3.2:1b`, `qwen2.5:1.5b` | Fastest, weaker answers |
| 16 GB+ | `llama3.1:8b`, `qwen2.5:7b`, `mistral` | Noticeably better answers |

Switch with `ollama pull <model>`, then set `LLM_MODEL=<model>` in `.env`.
Changing the LLM does **not** require re-indexing. Only changing `EMBED_MODEL` does.

`mxbai-embed-large` is a higher-quality (bigger) alternative embedding model.

---

## Project structure

```
local-rag/
├── app.py               # Streamlit web UI
├── chat.py              # Terminal chat (interactive or one-shot)
├── ingest.py            # Index documents into the vector DB
├── config.py            # Settings (read from .env / environment)
├── rag/
│   ├── loaders.py       # PDF / DOCX / TXT / MD / CSV / HTML → text
│   ├── chunker.py       # Recursive splitter with overlap
│   ├── ollama_client.py # Embeddings + streaming chat via Ollama HTTP API
│   ├── store.py         # ChromaDB wrapper (persistent, cosine similarity)
│   └── pipeline.py      # ingest(), retrieve(), ask(), prompt template
├── documents/           # Put your files here (sample included)
├── tests/test_chunker.py
├── requirements.txt
├── .env.example
├── setup.sh / setup.bat # One-command setup
└── README.md
```

Run tests with `pytest`.

---

## Troubleshooting

| Problem | Fix |
|---|---|
| `Cannot reach Ollama at http://localhost:11434` | Open the Ollama app, or run `ollama serve` in another terminal. |
| `model "…" not found` | Run `ollama pull <model name>`. |
| Answers are slow | Use a smaller model (`llama3.2:1b`), lower `TOP_K`, and close heavy apps. The first answer is always slower because the model is loading into memory. |
| `no text found` for a PDF | It is a scanned or image-only PDF. Run OCR first, e.g. `ocrmypdf in.pdf out.pdf` (free), then index `out.pdf`. |
| "I couldn't find that in your documents" when the info is there | Increase `TOP_K` to 6–8, rephrase using words from the document, or try `CHUNK_SIZE=600`. |
| Changed `EMBED_MODEL` and now get errors | Run `python ingest.py --reset` (vector sizes differ between models). |
| `streamlit: command not found` | Activate the virtual environment first. |
| Windows: `setup.bat` can't find `python` | Reinstall Python and tick **"Add python.exe to PATH"**. |

---

## Ideas for extending it

- **Better retrieval:** add hybrid keyword + vector search (e.g. `rank-bm25`), or a reranker.
- **More formats:** add a loader in `rag/loaders.py` (e.g. `.pptx` via `python-pptx`, `.epub`).
- **OCR:** plug `pytesseract` into the PDF loader for scanned documents.
- **API:** wrap `rag.pipeline.ask()` in a small FastAPI endpoint to use it from other apps.
- **Multiple knowledge bases:** set a different `COLLECTION` per project in `.env`.

```
If something fails on Linux:

The setup script says venv is missing (common on Ubuntu/Debian): run sudo apt install python3-venv python3-pip, then bash setup.sh again.
It needs Python 3.10 or newer. Check with python3 --version.
Ollama isn't running: the Linux installer normally starts it in the background. If it isn't running, use sudo systemctl start ollama, or run ollama serve in a separate terminal.
You have an NVIDIA GPU: Ollama uses it automatically if the drivers are installed. Without one it runs on the CPU, which is slower but works.
```


## License

MIT. Use it however you like.
