# 01 — Azure Portal Setup (UI only)

This guide builds everything the RAG solution needs by clicking through **portal.azure.com** and **ai.azure.com** (Microsoft Foundry portal). No CLI or templates.

> **Portal labels change often.** If a button name below doesn't match exactly, look for the closest equivalent — the flow stays the same. Names checked against Microsoft Learn in Dec 2026.

**Time:** 30–45 minutes  **You need:** an Azure subscription where you are *Owner* (or *Contributor* + *User Access Administrator*) so you can assign roles.

---

## Naming used in this guide

| Resource | Name used here | Notes |
|---|---|---|
| Resource group | `rg-rag-demo` | |
| Region | `East US 2` | Use **one region for everything**. AI Search and the embedding model should be in the same region for the wizard. Sweden Central / West Europe / Central India also work if the models are available there. |
| Foundry resource | `aif-rag-demo-<initials>` | must be globally unique |
| Foundry project | `rag-project` | |
| Storage account | `stragdemo<initials><digits>` | lowercase letters/numbers only, globally unique |
| Blob container | `docs` | |
| AI Search service | `srch-rag-demo-<initials>` | globally unique |
| Index | `rag-docs-index` | |
| Chat model deployment | `gpt-4o-mini` | any current chat model works (e.g. gpt-4.1-mini) |
| Embedding deployment | `text-embedding-3-small` | wizard supports ada-002, 3-small, 3-large |

---

## Step 1 — Create the resource group

1. Go to **portal.azure.com** → search bar → **Resource groups** → **+ Create**.
2. Subscription: yours. Resource group: `rg-rag-demo`. Region: `East US 2`.
3. **Review + create** → **Create**.

---

## Step 2 — Create the Microsoft Foundry resource and project

1. Open **https://ai.azure.com** and sign in (same account).
2. Click **+ Create new** (or **Create project**) → choose **Microsoft Foundry resource** (recommended type; supports Agents).
3. Project name: `rag-project`.
4. Expand **Advanced options**:
   - Subscription: yours
   - Resource group: `rg-rag-demo`
   - Foundry resource name: `aif-rag-demo-<initials>`
   - Region: `East US 2`
5. **Create**. Wait 2–4 minutes.

### 2a. Deploy the chat model
1. In the project, left menu → **Models + endpoints** (or **Model catalog**) → **+ Deploy model** → **Deploy base model**.
2. Search `gpt-4o-mini` → **Confirm**.
3. Deployment name: `gpt-4o-mini`. Deployment type: **Global Standard** (or Standard). Leave TPM default (raise to ~50K if allowed).
4. **Deploy**.

### 2b. Deploy the embedding model
1. **+ Deploy model** → **Deploy base model** → `text-embedding-3-small` → **Confirm**.
2. Deployment name: `text-embedding-3-small` → **Deploy**.

### 2c. Note the endpoints
- Project **Overview** page → copy **Project endpoint** (`https://…services.ai.azure.com/api/projects/rag-project`) → this is `FOUNDRY_PROJECT_ENDPOINT`.
- Same page / or Azure portal → your Foundry resource → **Keys and Endpoint** → copy the **Azure OpenAI** endpoint (`https://<resource>.openai.azure.com/`) → `AZURE_OPENAI_ENDPOINT`. Copy **Key 1** only if you'll use `AUTH_MODE=key`.

---

## Step 3 — Create the Storage account and upload the data

1. Azure portal → **Storage accounts** → **+ Create**.
2. **Basics**: Resource group `rg-rag-demo`; name `stragdemo<initials><digits>`; Region `East US 2`; Performance **Standard**; Redundancy **LRS** (cheapest).
3. **Advanced**: keep *Allow enabling anonymous access on individual containers* **unchecked**.
4. **Review + create** → **Create** → **Go to resource**.
5. Left menu → **Data storage → Containers** → **+ Container** → name `docs`, access level **Private** → **Create**.
6. Open `docs` → **Upload** → select `data/aurora_employee_handbook.pdf` (and/or the `.md`) from this repo → **Upload**.

> If uploading fails with an authorization error, on the Upload pane switch *Authentication method* to *Access key*, or give yourself **Storage Blob Data Contributor** on the account (Step 5).

---

## Step 4 — Create Azure AI Search

1. Azure portal → **AI Search** → **+ Create**.
2. **Basics**: Resource group `rg-rag-demo`; service name `srch-rag-demo-<initials>`; Location `East US 2`; Pricing tier **Basic** (recommended). *Free* works for a quick look but has limits (one per subscription, small storage, managed identity limits).
3. **Review + create** → **Create** → **Go to resource**.
4. Copy the **Url** from Overview → `AZURE_SEARCH_ENDPOINT`.

### 4a. Allow both keys and Entra ID (RBAC)
1. AI Search → **Settings → Keys**.
2. *API access control* → select **Both** (Role-based access control and API keys) → **Save**.

### 4b. Turn on the system-assigned managed identity
1. AI Search → **Settings → Identity** → **System assigned** tab → Status **On** → **Save** → **Yes**.

### 4c. (Optional) Semantic ranker
1. AI Search → **Settings → Semantic ranker** → choose **Free** plan. Set `SEARCH_USE_SEMANTIC=true` in `.env` later if you enable it.

---

## Step 5 — Assign roles (the step most people miss)

Use **Access control (IAM) → + Add → Add role assignment** on the resource listed in the *Scope* column. For managed identities choose *Assign access to: Managed identity* and pick the service.

| # | Scope (open this resource) | Role | Assign to | Why |
|---|---|---|---|---|
| 1 | Storage account | **Storage Blob Data Reader** | AI Search managed identity | Indexer reads blobs |
| 2 | Foundry resource (`aif-rag-demo-…`) | **Cognitive Services OpenAI User** | AI Search managed identity | Indexer + query vectorizer call the embedding model |
| 3 | AI Search | **Search Index Data Reader** | **Your user** | Local app queries the index (Entra auth) |
| 4 | AI Search | **Search Service Contributor** + **Search Index Data Contributor** | **Your user** | Manage index / run wizard with RBAC |
| 5 | Foundry resource | **Cognitive Services OpenAI User** | **Your user** | Local app calls the chat model (Entra auth) |
| 6 | Foundry project / resource | **Azure AI User** | **Your user** | Create and run agents |
| 7 | AI Search | **Search Index Data Reader** + **Search Service Contributor** | Foundry **project** managed identity | Agent's Azure AI Search tool (when connection uses Entra ID) |
| 8 | Storage account | **Storage Blob Data Contributor** | **Your user** *(optional)* | Upload files with Entra auth |

> Role assignments take **5–10 minutes** to propagate. 403 errors right after assigning roles are normal — wait and retry.

---

## Step 6 — Build the index with *Import data (new)*

1. AI Search → **Overview** → **Import data (new)**.
2. Data source: **Azure Blob Storage**.
3. Scenario: **RAG** (text). *(Choose Multimodal RAG only if your docs are image-heavy.)*
4. **Connect to your data**
   - Subscription / Storage account: `stragdemo…`
   - Blob container: `docs`
   - Parsing mode: **Default**
   - ✅ *Authenticate using managed identity* → *System-assigned*
   - Next
5. **Vectorize your text**
   - Kind: **Azure OpenAI** (or *Foundry / Azure AI Foundry project*, depending on what the wizard lists)
   - Subscription → your Foundry resource → model deployment `text-embedding-3-small`
   - Authentication type: **System assigned identity**
   - ✅ acknowledge the cost note → Next
6. **Vectorize and enrich images**: skip → Next.
7. **Advanced settings**
   - ✅ Enable semantic ranker (if you did 4c)
   - Schedule: **Once** (or Hourly if you'll keep adding docs)
   - Next
8. **Review and create** → *Objects name prefix*: `rag-docs-index` → **Create**.

The wizard creates: data source, skillset (split → embed), **index** `rag-docs-index`, and **indexer** `rag-docs-index-indexer`.
Default index fields: `chunk_id` (key), `parent_id`, `chunk` (text), `title` (file name), `text_vector` (embedding). The index also gets a **vectorizer**, so queries can be sent as plain text and AI Search embeds them for you — that's why `src/rag_core.py` contains no embedding code.

### 6a. Check the indexer
AI Search → **Search management → Indexers** → `rag-docs-index-indexer` → status should be **Success** with *Docs succeeded ≥ 1*. If it failed, open the run for the error message (see `05_TROUBLESHOOTING.md`).

---

## Step 7 — Test in Search explorer

1. AI Search → **Search management → Indexes** → `rag-docs-index` → **Search explorer**.
2. Type `how many days of earned leave` → **Search**.
3. You should see chunks from `aurora_employee_handbook` mentioning **18 days of Earned Leave**.
4. *View → JSON view* lets you try hybrid queries, e.g.:

```json
{
  "search": "work from home internet reimbursement",
  "count": true,
  "select": "title, chunk",
  "vectorQueries": [
    { "kind": "text", "text": "work from home internet reimbursement", "fields": "text_vector", "k": 5 }
  ]
}
```

✅ The data layer is ready. Continue with **[02_FOUNDRY_AGENT_SETUP.md](02_FOUNDRY_AGENT_SETUP.md)** and/or run the local app (README → *Local app*).
