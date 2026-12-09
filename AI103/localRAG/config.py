"""Central configuration. Every value can be overridden with an environment
variable or a `.env` file in the project root (see `.env.example`)."""
import os
from pathlib import Path

try:  # optional: load .env if python-dotenv is installed
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass

BASE_DIR = Path(__file__).resolve().parent

# --- Ollama (local LLM server) ---
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434").rstrip("/")
LLM_MODEL = os.getenv("LLM_MODEL", "llama3.2:3b")
EMBED_MODEL = os.getenv("EMBED_MODEL", "nomic-embed-text")
TEMPERATURE = float(os.getenv("TEMPERATURE", "0.1"))
NUM_CTX = int(os.getenv("NUM_CTX", "4096"))  # LLM context window (tokens)

# --- Storage ---
DOCS_DIR = Path(os.getenv("DOCS_DIR", BASE_DIR / "documents"))
DB_DIR = Path(os.getenv("DB_DIR", BASE_DIR / "chroma_db"))
COLLECTION = os.getenv("COLLECTION", "documents")

# --- Chunking & retrieval ---
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "1000"))  # characters
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "200"))  # characters
TOP_K = int(os.getenv("TOP_K", "4"))  # chunks sent to the LLM
HISTORY_TURNS = int(os.getenv("HISTORY_TURNS", "3"))  # past Q/A pairs kept in chat

SUPPORTED_EXTENSIONS = {".pdf", ".txt", ".md", ".markdown", ".docx", ".csv", ".html", ".htm"}
