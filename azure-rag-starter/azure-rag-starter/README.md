# Azure RAG Starter (Portal / UI-first)

A minimal, production-minded **Retrieval-Augmented Generation (RAG)** starter on Azure.
Everything on the Azure side is set up by **clicking through the Azure portal and the Microsoft Foundry portal** — no Bicep/Terraform required. The Python code in this repo is only a thin chat client on top.

You get two ways to chat with your documents:

| Option | What it is | Where it runs |
|---|---|---|
| **A. Foundry Agent (no-code)** | An agent in Microsoft Foundry with the **Azure AI Search** knowledge tool attached | Foundry portal playground (+ optional `src/agent_chat.py`) |
| **B. Custom RAG app** | A Streamlit chat UI that runs hybrid search on Azure AI Search and answers with an Azure OpenAI chat model, with citations | Your laptop / any container host (`src/app.py`) |

Both use the **same search index**, built by the Azure AI Search **Import data (new)** wizard from the sample document in `data/`.

---

## Architecture

```
 data/*.pdf|*.md
       │  (upload via portal)
       ▼
 ┌──────────────────┐   indexer (chunk + embed)   ┌───────────────────────┐
 │ Azure Blob       │ ──────────────────────────▶ │ Azure AI Search       │
 │ Storage: "docs"  │                             │ index: rag-docs-index │
 └──────────────────┘                             │ (keyword + vector)    │
                                                  └──────────┬────────────┘
         text-embedding-3-small (Foundry / Azure OpenAI) ◀───┤ integrated vectorizer
                                                             │
            ┌────────────────────────────────────────────────┴───────────┐
            ▼                                                            ▼
 ┌───────────────────────────┐                         ┌─────────────────────────────┐
 │ A. Foundry Agent          │                         │ B. Streamlit app (src/app.py)│
 │  tool: Azure AI Search    │                         │  hybrid search → gpt-4o-mini │
 │  model: gpt-4o-mini       │                         │  answer + [doc] citations    │
 └───────────────────────────┘                         └─────────────────────────────┘
```

---

## Repo layout

```
azure-rag-starter/
├── README.md                     ← you are here (quick start)
├── docs/
│   ├── 01_AZURE_PORTAL_SETUP.md  ← step-by-step UI setup (resource group → index)
│   ├── 02_FOUNDRY_AGENT_SETUP.md ← step-by-step UI setup of the agent
│   ├── 03_SAMPLE_QUESTIONS.md    ← test questions + expected answers
│   ├── 04_SECURITY_PUBLIC_REPO.md← rules for keeping a PUBLIC repo safe
│   └── 05_TROUBLESHOOTING.md
├── data/
│   ├── aurora_employee_handbook.md   ← sample knowledge document (fictional company)
│   └── aurora_employee_handbook.pdf  ← same content as PDF (upload either/both)
├── src/
│   ├── config.py        ← reads settings from .env
│   ├── rag_core.py      ← retrieval + prompt + generation
│   ├── app.py           ← Streamlit chat UI (Option B)
│   └── agent_chat.py    ← CLI chat with the Foundry agent (Option A)
├── scripts/
│   └── check_setup.py   ← verifies env vars, search index and model deployment
├── .env.example         ← copy to .env and fill in (never commit .env)
├── .gitignore
├── requirements.txt
└── LICENSE
```

---

## Quick start

### 1. Azure side (UI only, ~30–45 min)

Follow **[docs/01_AZURE_PORTAL_SETUP.md](docs/01_AZURE_PORTAL_SETUP.md)**. In short:

1. Create a **resource group** `rg-rag-demo` (pick one region that has both Azure AI Search and the OpenAI models, e.g. *East US 2*, *Sweden Central*).
2. Create a **Microsoft Foundry** resource + project and deploy two models:
   `gpt-4o-mini` (chat) and `text-embedding-3-small` (embeddings).
3. Create a **Storage account** → container `docs` → upload the files from `data/`.
4. Create **Azure AI Search** (Basic tier recommended; Free works for a demo).
5. Turn on managed identity + assign roles (table in the doc).
6. In Azure AI Search, run **Import data (new)** → *RAG* → Blob `docs` → vectorize with `text-embedding-3-small` → index name `rag-docs-index`.
7. Test in **Search explorer**.

Then **[docs/02_FOUNDRY_AGENT_SETUP.md](docs/02_FOUNDRY_AGENT_SETUP.md)** to build the agent:
Foundry portal → **Agents** → **New agent** → add **Knowledge → Azure AI Search** → choose `rag-docs-index` → paste the instructions → test in the playground.

### 2. Local app (Option B)

Requires Python 3.10+.

```bash
git clone https://github.com/<your-user>/azure-rag-starter.git
cd azure-rag-starter

python -m venv .venv
# Windows: .venv\Scripts\activate     macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env        # Windows: copy .env.example .env
# edit .env with your endpoints / deployment names (see table below)

python scripts/check_setup.py      # should print all ✅
streamlit run src/app.py           # opens http://localhost:8501
```

**Authentication:** the recommended mode is keyless (`AUTH_MODE=entra`). Run `az login` once and make sure *your user* has the roles listed in the setup doc. For a quick demo you can use `AUTH_MODE=key` and paste keys into `.env` — **never commit that file**.

### 3. Agent from code (optional, Option A)

```bash
az login
python src/agent_chat.py
```

---

## Configuration (`.env`)

| Variable | Example | Where to find it |
|---|---|---|
| `AUTH_MODE` | `entra` or `key` | your choice |
| `AZURE_SEARCH_ENDPOINT` | `https://srch-rag-demo.search.windows.net` | AI Search → Overview → *Url* |
| `AZURE_SEARCH_INDEX` | `rag-docs-index` | name you gave in the wizard |
| `AZURE_SEARCH_API_KEY` | *(key mode only)* | AI Search → Settings → Keys → *Query key* |
| `AZURE_OPENAI_ENDPOINT` | `https://<foundry-resource>.openai.azure.com/` | Foundry resource → *Keys and Endpoint* (Azure OpenAI endpoint) |
| `AZURE_OPENAI_API_KEY` | *(key mode only)* | same page |
| `AZURE_OPENAI_API_VERSION` | `2024-10-21` | GA version; newer works too |
| `AZURE_OPENAI_CHAT_DEPLOYMENT` | `gpt-4o-mini` | Foundry → Models + endpoints → *deployment name* |
| `SEARCH_TOP_K` | `5` | number of chunks to retrieve |
| `SEARCH_USE_SEMANTIC` | `false` | `true` if you enabled semantic ranker |
| `FOUNDRY_PROJECT_ENDPOINT` | `https://<res>.services.ai.azure.com/api/projects/<project>` | Foundry project → Overview |
| `FOUNDRY_AGENT_NAME` | `hr-policy-agent` | name of the agent you created |

The index fields the app expects are the **defaults created by the Import data (new) wizard**: `chunk_id`, `parent_id`, `chunk`, `title`, `text_vector`. If your field names differ, change them in `src/config.py`.

---

## Adding your own data

1. Upload PDFs / DOCX / MD / TXT / PPTX into the `docs` blob container.
2. AI Search → **Indexers** → `rag-docs-index-indexer` → **Run** (or set a schedule in the wizard).
3. New content is searchable by both the app and the agent — no code change.

> ⚠️ This repo is **public**. Only put **non-confidential** documents in `data/`. Real company documents should go straight to Blob Storage, never into Git. See [docs/04_SECURITY_PUBLIC_REPO.md](docs/04_SECURITY_PUBLIC_REPO.md).

---

## Cost notes (approximate, check the Azure pricing calculator)

- **Azure AI Search Basic** is a fixed monthly cost and is the main cost driver; **Free** tier costs nothing but has limits (1 per subscription, 50 MB, no managed identity on some features).
- Model calls (chat + embeddings) are pay-per-token and tiny for this sample.
- Storage is negligible.
- **Delete the resource group `rg-rag-demo` when you are done** to stop all charges.

---

## Cleanup

Azure portal → Resource groups → `rg-rag-demo` → **Delete resource group**.

## License

MIT — see [LICENSE](LICENSE). The sample document describes a **fictional** company; any resemblance to real organisations is coincidental.
