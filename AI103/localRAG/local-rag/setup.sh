#!/usr/bin/env bash
# One-time setup for macOS / Linux.  Usage:  bash setup.sh
set -e
cd "$(dirname "$0")"

LLM_MODEL="${LLM_MODEL:-llama3.2:3b}"
EMBED_MODEL="${EMBED_MODEL:-nomic-embed-text}"

echo "==> Checking Python"
PY=$(command -v python3 || command -v python || true)
if [ -z "$PY" ]; then echo "Python 3.10+ is required: https://www.python.org/downloads/"; exit 1; fi
"$PY" -c 'import sys; assert sys.version_info >= (3,10), "Python 3.10+ required"'

echo "==> Creating virtual environment (.venv)"
"$PY" -m venv .venv
# shellcheck disable=SC1091
source .venv/bin/activate
pip install --upgrade pip >/dev/null
pip install -r requirements.txt

echo "==> Checking Ollama"
if ! command -v ollama >/dev/null 2>&1; then
  echo "Ollama is not installed."
  echo "  macOS : download from https://ollama.com/download"
  echo "  Linux : curl -fsSL https://ollama.com/install.sh | sh"
  echo "Then re-run: bash setup.sh"
  exit 1
fi
if ! curl -s http://localhost:11434/api/tags >/dev/null; then
  echo "Starting Ollama in the background..."
  (ollama serve >/dev/null 2>&1 &) ; sleep 3
fi

echo "==> Downloading models (one time; ~2.3 GB total)"
ollama pull "$EMBED_MODEL"
ollama pull "$LLM_MODEL"

mkdir -p documents
[ -f .env ] || cp .env.example .env

echo ""
echo "Setup complete. Next:"
echo "  source .venv/bin/activate"
echo "  python ingest.py          # index files in ./documents"
echo "  streamlit run app.py      # web UI   (or: python chat.py)"
