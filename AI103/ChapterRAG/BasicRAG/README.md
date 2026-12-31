# RAG on Microsoft Foundry (Azure AI Foundry) — 20-Minute End-to-End Demo

> **Note:** *Azure AI Foundry* was renamed **Microsoft Foundry** (Nov 2025). Same portal: **https://ai.azure.com**. Older docs and screenshots may still say "Azure AI Foundry".

A minimal **Retrieval-Augmented Generation (RAG)** app:

```
 your files (.txt/.md/.pdf)
        │  chunk
        ▼
 Foundry: text-embedding-3-small ──► Azure AI Search (vector + keyword index)
                                              │  hybrid search (top 5 chunks)
 user question ──► embed ─────────────────────┘
                                              ▼
                         Foundry: gpt-4.1-mini ──► grounded answer + [citations]
```

## Project files

| File | Purpose |
|---|---|
| `rag.py` | Ingest, index, retrieve, answer (single script) |
| `requirements.txt` | Python dependencies |
| `.env.example` | Template for your keys/endpoints |
| `data/` | Put your documents here (a sample policy file is auto-created if empty) |

---

## ⏱️ Timeline (≈20 min)

| Step | Time |
|---|---|
| 1. Prerequisites | 2 min |
| 2. Create Foundry resource + project | 4 min |
| 3. Deploy 2 models | 3 min |
| 4. Create Azure AI Search (Free) | 3 min |
| 5. Local setup + `.env` | 3 min |
| 6. Ingest + chat | 3 min |
| 7. Clean up | 2 min |

---

## 1. Prerequisites

- Azure subscription ([free account](https://azure.microsoft.com/free) works — comes with trial credit)
- Python **3.10+**
- (Optional) Azure CLI: `az login`

## 2. Create a Foundry resource + project

1. Go to **https://ai.azure.com** → sign in.
2. **Create new** → **Foundry resource / project**.
3. Fill in:
   - Project name: `rag-demo`
   - Resource group: **create new** → `rg-rag-demo` (makes cleanup one click)
   - Region: `East US 2` or `Sweden Central` (good model availability)
4. Click **Create** and wait ~1–2 min.

## 3. Deploy the two models

In your project → **Models + endpoints** (or **Model catalog**) → **Deploy model**:

| Model | Deployment name | Deployment type | Purpose |
|---|---|---|---|
| `text-embedding-3-small` | `text-embedding-3-small` | Global Standard / Standard | Embeddings |
| `gpt-4.1-mini` *(or `gpt-4o-mini`, or any newer "mini" model offered)* | `gpt-4.1-mini` | Global Standard | Answer generation |

> Keep TPM (tokens-per-minute) at the default — plenty for a demo.
> If you name deployments differently, update `CHAT_DEPLOYMENT` / `EMBED_DEPLOYMENT` in `.env`.

**Get your endpoint + key:** project **Overview** (or the deployment page) → copy
- **Azure OpenAI endpoint** → looks like `https://<resource>.openai.azure.com`
- **API key**

## 4. Create Azure AI Search (Free tier)

1. **Azure portal** (https://portal.azure.com) → **Create a resource** → search **"Azure AI Search"** → Create.
2. Resource group: `rg-rag-demo` · Name: `ragdemo-search-<yourinitials>` (globally unique) · Region: same as above.
3. **Pricing tier → Change → Free** (50 MB, 3 indexes — fine for a demo; 1 free service per subscription).
4. **Review + create**.
5. Once deployed, copy:
   - **Url** from Overview → `https://<name>.search.windows.net`
   - **Settings → Keys → Primary admin key**

<details>
<summary>Optional: do steps 2–4 with Azure CLI instead</summary>

```bash
RG=rg-rag-demo; LOC=eastus2; AI=ragdemo-ai-$RANDOM; SRCH=ragdemo-search-$RANDOM

az group create -n $RG -l $LOC

# Foundry (AI Services) resource
az cognitiveservices account create -n $AI -g $RG -l $LOC \
  --kind AIServices --sku S0 --custom-domain $AI --yes

# Model deployments (check versions available in your region if this errors)
az cognitiveservices account deployment create -n $AI -g $RG \
  --deployment-name text-embedding-3-small --model-name text-embedding-3-small \
  --model-version 1 --model-format OpenAI --sku-name GlobalStandard --sku-capacity 50
az cognitiveservices account deployment create -n $AI -g $RG \
  --deployment-name gpt-4.1-mini --model-name gpt-4.1-mini \
  --model-version 2025-04-14 --model-format OpenAI --sku-name GlobalStandard --sku-capacity 50

# Azure AI Search, Free tier
az search service create -n $SRCH -g $RG -l $LOC --sku free

# Print values for .env
echo "FOUNDRY_ENDPOINT=https://$AI.openai.azure.com"
echo "FOUNDRY_API_KEY=$(az cognitiveservices account keys list -n $AI -g $RG --query key1 -o tsv)"
echo "SEARCH_ENDPOINT=https://$SRCH.search.windows.net"
echo "SEARCH_API_KEY=$(az search admin-key show --service-name $SRCH -g $RG --query primaryKey -o tsv)"
```
</details>

## 5. Local setup

```bash
mkdir rag-foundry && cd rag-foundry
# copy rag.py, requirements.txt, .env.example here

python -m venv .venv
# Windows: .venv\Scripts\activate     macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env      # Windows: copy .env.example .env
# edit .env and paste the 4 values from steps 3 and 4
```

## 6. Run it

```bash
# (optional) drop your own PDFs / .txt / .md files into ./data
python rag.py ingest
```
Expected output:
```
Loading documents...
  loaded sample_travel_policy.txt (812 chars)
Created 1 chunks. Embedding...
Index 'rag-demo-index' ready.
  uploaded 1/1 chunks
Ingest complete.
```

Ask questions:
```bash
python rag.py ask "What is the hotel limit in London?"
python rag.py chat
```
Example:
```
You: Can I fly business class?
Assistant: Business class requires VP approval. Economy is standard for flights under
6 hours and premium economy is allowed for flights over 6 hours [sample_travel_policy.txt].
(tokens: 412 in / 38 out)
```

You can also inspect the index in **Azure portal → AI Search → Indexes → rag-demo-index → Search explorer**.

## 7. Clean up (important!)

```bash
python rag.py cleanup                       # deletes only the index
az group delete -n rg-rag-demo --yes        # deletes EVERYTHING (recommended)
```
Or portal → Resource groups → `rg-rag-demo` → **Delete resource group**.

---

## 💰 Cost of this demo

Foundry has **no platform fee** — you pay only for model tokens and the search service.

| Component | Demo usage | Approx. cost |
|---|---|---|
| Azure AI Search — **Free tier** | 1 index, < 50 MB | **$0** |
| `text-embedding-3-small` (~$0.02 / 1M tokens) | ~100 pages ≈ 100K tokens | **~$0.002** |
| `gpt-4.1-mini` (~$0.40 in / $1.60 out per 1M tokens) | 50 questions × ~2.5K in + 300 out | **~$0.07** |
| Foundry resource / project itself | — | **$0** |
| **Total** | | **≈ $0.10 (≈ ₹8–10)** |

With `gpt-4o-mini` (~$0.15 in / $0.60 out per 1M) it's even less (~$0.03).
On a **free Azure account**, this is fully covered by trial credit.

**⚠️ Where costs can surprise you**

| Choice | Cost |
|---|---|
| Azure AI Search **Basic** instead of Free | ~$0.10/hour ≈ **~$75/month** — billed while it exists, even when idle |
| Azure AI Search **Standard S1** | ~$250/month |
| Using `gpt-4.1` / `gpt-4o` (full) instead of mini | ~5–15× more per token (still < $1 for a demo) |
| Semantic ranker, Foundry Agent Service, Blob storage, App Service | Extra (not used here) |

> Prices are approximate pay-as-you-go list prices in USD and vary by region/currency and change over time.
> Check the **[Azure OpenAI pricing page](https://azure.microsoft.com/pricing/details/azure-openai/)**, **[Azure AI Search pricing](https://azure.microsoft.com/pricing/details/search/)**, and the **[Pricing Calculator](https://azure.microsoft.com/pricing/calculator/)** before production use.
> Tip: set a **Budget alert** (Cost Management → Budgets → e.g. $5) on the subscription.

---

## 🛠 Troubleshooting

| Error | Fix |
|---|---|
| `DeploymentNotFound` / 404 | Deployment name in `.env` must match exactly what you named it in Foundry |
| `401 Unauthorized` | Wrong key, or endpoint mixed up (Foundry key ≠ Search key) |
| `429 Too Many Requests` | Raise the deployment's TPM, or wait a few seconds |
| `Model not available in region` | Pick another region (East US 2 / Sweden Central) or a different mini model |
| Search: `Forbidden` / quota | You already have a Free search service in this subscription — reuse it or use Basic (and delete it after) |
| Vector dimension mismatch | `EMBED_DIMENSIONS` must be 1536 for `text-embedding-3-small` (3072 for `-large`); re-run `ingest` |
| Empty answers from PDFs | PDF is scanned images — use text PDFs, or add Azure Document Intelligence OCR |

## 🚀 Next steps (beyond the demo)

- **Keyless auth:** swap API keys for `DefaultAzureCredential` (Entra ID) + RBAC roles (*Foundry User*, *Search Index Data Contributor*).
- **Better retrieval:** enable **semantic ranker** (Basic tier+), tune chunk size, add metadata filters.
- **No-code option:** Foundry portal → Playground → **Add your data** / **Foundry IQ knowledge base**.
- **Evaluate quality:** Foundry **Evaluations** (groundedness, relevance).
- **Ship it:** wrap `answer()` in FastAPI/Streamlit and deploy to Azure Container Apps.
