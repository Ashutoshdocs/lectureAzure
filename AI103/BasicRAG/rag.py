"""
rag.py - Minimal end-to-end RAG on Microsoft Foundry (formerly Azure AI Foundry)

Pipeline:
  1. Load .txt / .md / .pdf files from ./data
  2. Split into overlapping chunks
  3. Embed chunks with a Foundry-deployed embedding model (text-embedding-3-small)
  4. Store chunks + vectors in an Azure AI Search index (hybrid: keyword + vector)
  5. At question time: embed question -> hybrid search -> send top chunks to chat model
  6. Print grounded answer with [source] citations

Usage:
  python rag.py ingest          # build / rebuild the index from ./data
  python rag.py ask "question"  # one-shot question
  python rag.py chat            # interactive Q&A loop
  python rag.py cleanup         # delete the search index
"""

import hashlib
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI
from azure.core.credentials import AzureKeyCredential
from azure.search.documents import SearchClient
from azure.search.documents.indexes import SearchIndexClient
from azure.search.documents.indexes.models import (
    HnswAlgorithmConfiguration,
    SearchableField,
    SearchField,
    SearchFieldDataType,
    SearchIndex,
    SimpleField,
    VectorSearch,
    VectorSearchProfile,
)
from azure.search.documents.models import VectorizedQuery

# --------------------------------------------------------------------------
# Config (from .env)
# --------------------------------------------------------------------------
load_dotenv()

FOUNDRY_ENDPOINT = os.environ["FOUNDRY_ENDPOINT"].rstrip("/")   # https://<resource>.openai.azure.com
FOUNDRY_API_KEY = os.environ["FOUNDRY_API_KEY"]
CHAT_DEPLOYMENT = os.getenv("CHAT_DEPLOYMENT", "gpt-4.1-mini")
EMBED_DEPLOYMENT = os.getenv("EMBED_DEPLOYMENT", "text-embedding-3-small")
EMBED_DIMENSIONS = int(os.getenv("EMBED_DIMENSIONS", "1536"))

SEARCH_ENDPOINT = os.environ["SEARCH_ENDPOINT"].rstrip("/")     # https://<name>.search.windows.net
SEARCH_API_KEY = os.environ["SEARCH_API_KEY"]                   # admin key
INDEX_NAME = os.getenv("SEARCH_INDEX", "rag-demo-index")

DATA_DIR = Path(os.getenv("DATA_DIR", "data"))
CHUNK_SIZE = 1000      # characters
CHUNK_OVERLAP = 200    # characters
TOP_K = 5

# Foundry exposes an OpenAI-compatible v1 endpoint, so the standard OpenAI SDK works.
llm = OpenAI(base_url=f"{FOUNDRY_ENDPOINT}/openai/v1/", api_key=FOUNDRY_API_KEY)

search_cred = AzureKeyCredential(SEARCH_API_KEY)
index_client = SearchIndexClient(SEARCH_ENDPOINT, search_cred)
search_client = SearchClient(SEARCH_ENDPOINT, INDEX_NAME, search_cred)


# --------------------------------------------------------------------------
# 1. Load documents
# --------------------------------------------------------------------------
SAMPLE_DOC = """Contoso Travel - Employee Travel Policy (sample)

Booking: All flights must be booked through the Contoso Travel portal at least 14 days
before departure. Economy class is standard for flights under 6 hours; premium economy
is allowed for flights over 6 hours. Business class requires VP approval.

Hotels: The nightly hotel limit is USD 200 in most cities and USD 300 in New York,
London, Tokyo and Singapore. Employees should choose hotels from the preferred list.

Meals: The daily meal allowance is USD 75. Alcohol is not reimbursable.

Expenses: Submit all receipts in the expense tool within 30 days of returning.
Late submissions after 60 days are not reimbursed.

Support: For travel emergencies call the 24x7 Contoso Travel desk at +1-555-0100.
"""


def load_documents() -> list[tuple[str, str]]:
    """Return list of (source_name, text). Creates a sample file if ./data is empty."""
    DATA_DIR.mkdir(exist_ok=True)
    files = [p for p in DATA_DIR.rglob("*") if p.suffix.lower() in {".txt", ".md", ".pdf"}]
    if not files:
        sample = DATA_DIR / "sample_travel_policy.txt"
        sample.write_text(SAMPLE_DOC, encoding="utf-8")
        print(f"No files in {DATA_DIR}/ - created {sample.name} so you can test right away.")
        files = [sample]

    docs = []
    for path in files:
        if path.suffix.lower() == ".pdf":
            from pypdf import PdfReader
            reader = PdfReader(str(path))
            text = "\n".join((page.extract_text() or "") for page in reader.pages)
        else:
            text = path.read_text(encoding="utf-8", errors="ignore")
        if text.strip():
            docs.append((path.name, text))
            print(f"  loaded {path.name} ({len(text):,} chars)")
    return docs


# --------------------------------------------------------------------------
# 2. Chunk
# --------------------------------------------------------------------------
def chunk_text(text: str, size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list[str]:
    text = " ".join(text.split())  # normalise whitespace
    chunks, start = [], 0
    while start < len(text):
        end = min(start + size, len(text))
        # try to end on a sentence boundary
        if end < len(text):
            dot = text.rfind(". ", start, end)
            if dot > start + size // 2:
                end = dot + 1
        chunks.append(text[start:end].strip())
        if end >= len(text):
            break
        start = end - overlap
    return [c for c in chunks if c]


# --------------------------------------------------------------------------
# 3. Embed
# --------------------------------------------------------------------------
def embed(texts: list[str]) -> list[list[float]]:
    vectors = []
    for i in range(0, len(texts), 16):  # small batches stay under rate limits
        resp = llm.embeddings.create(model=EMBED_DEPLOYMENT, input=texts[i:i + 16])
        vectors.extend(d.embedding for d in resp.data)
    return vectors


# --------------------------------------------------------------------------
# 4. Index
# --------------------------------------------------------------------------
def create_index():
    fields = [
        SimpleField(name="id", type=SearchFieldDataType.String, key=True),
        SearchableField(name="content", type=SearchFieldDataType.String),
        SimpleField(name="source", type=SearchFieldDataType.String, filterable=True),
        SearchField(
            name="embedding",
            type=SearchFieldDataType.Collection(SearchFieldDataType.Single),
            searchable=True,
            vector_search_dimensions=EMBED_DIMENSIONS,
            vector_search_profile_name="vec-profile",
        ),
    ]
    vector_search = VectorSearch(
        algorithms=[HnswAlgorithmConfiguration(name="hnsw")],
        profiles=[VectorSearchProfile(name="vec-profile", algorithm_configuration_name="hnsw")],
    )
    index = SearchIndex(name=INDEX_NAME, fields=fields, vector_search=vector_search)
    index_client.create_or_update_index(index)
    print(f"Index '{INDEX_NAME}' ready.")


def ingest():
    print("Loading documents...")
    docs = load_documents()

    records = []
    for source, text in docs:
        for n, chunk in enumerate(chunk_text(text)):
            doc_id = hashlib.md5(f"{source}-{n}".encode()).hexdigest()
            records.append({"id": doc_id, "content": chunk, "source": source})
    print(f"Created {len(records)} chunks. Embedding...")

    vectors = embed([r["content"] for r in records])
    for r, v in zip(records, vectors):
        r["embedding"] = v

    create_index()
    for i in range(0, len(records), 500):
        results = search_client.upload_documents(records[i:i + 500])
        ok = sum(1 for r in results if r.succeeded)
        print(f"  uploaded {ok}/{len(results)} chunks")
    print("Ingest complete. Try:  python rag.py chat")


# --------------------------------------------------------------------------
# 5. Retrieve + generate
# --------------------------------------------------------------------------
SYSTEM_PROMPT = """You are a helpful assistant that answers ONLY from the provided sources.
Each source starts with [source_name]. Cite the source in square brackets after each fact,
e.g. [policy.pdf]. If the answer is not in the sources, say "I don't know based on the documents."
Be concise."""


def retrieve(question: str, k: int = TOP_K) -> list[dict]:
    qvec = embed([question])[0]
    vq = VectorizedQuery(vector=qvec, k_nearest_neighbors=k, fields="embedding")
    results = search_client.search(
        search_text=question,          # keyword part of hybrid search
        vector_queries=[vq],           # vector part
        select=["content", "source"],
        top=k,
    )
    return [{"source": r["source"], "content": r["content"]} for r in results]


def answer(question: str) -> str:
    hits = retrieve(question)
    if not hits:
        return "No documents found in the index. Run: python rag.py ingest"
    context = "\n\n".join(f"[{h['source']}]\n{h['content']}" for h in hits)
    resp = llm.chat.completions.create(
        model=CHAT_DEPLOYMENT,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"Sources:\n{context}\n\nQuestion: {question}"},
        ],
        temperature=0.2,
        max_tokens=600,
    )
    usage = resp.usage
    text = resp.choices[0].message.content
    return f"{text}\n\n(tokens: {usage.prompt_tokens} in / {usage.completion_tokens} out)"


def chat():
    print("RAG chat - type 'exit' to quit.\n")
    while True:
        try:
            q = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if q.lower() in {"exit", "quit", ""}:
            break
        print(f"\nAssistant: {answer(q)}\n")


def cleanup():
    index_client.delete_index(INDEX_NAME)
    print(f"Deleted index '{INDEX_NAME}'.")


# --------------------------------------------------------------------------
if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "chat"
    if cmd == "ingest":
        ingest()
    elif cmd == "ask":
        print(answer(" ".join(sys.argv[2:]) or "What is the hotel limit in London?"))
    elif cmd == "chat":
        chat()
    elif cmd == "cleanup":
        cleanup()
    else:
        print(__doc__)
