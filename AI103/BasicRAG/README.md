# Basic Azure AI Foundry RAG Agent

A beginner-friendly, portal-first practical that creates a RAG agent using:

- **Microsoft Foundry** (formerly Azure AI Foundry) – agent and model deployment
- **Azure AI Search / Foundry IQ** – document retrieval and vector/hybrid search
- **Azure Blob Storage** – source document storage
- **Python + Azure AI Projects SDK** – optional local client to create and chat with the agent
- **Microsoft Entra ID** – passwordless authentication from Azure CLI

> This project uses the current Foundry agent + Azure AI Search tool pattern. It assumes you create and populate the search index in the Azure portal, then connect that index to your Foundry project. The Python script creates a prompt agent and sends questions to it.

## 1. Architecture

```text
User question
    |
    v
Python client / Foundry playground
    |
    v
Microsoft Foundry Agent (chat model)
    |
    | Azure AI Search tool
    v
Azure AI Search index
    |
    v
Relevant document chunks + source metadata
    |
    v
Foundry model generates grounded answer + citations
```

## 2. Azure resources

Create the following resources in an Azure subscription:

| Resource | Suggested setup | Purpose |
|---|---|---|
| Microsoft Foundry project | New project in the Foundry portal | Hosts the agent and model |
| Model deployment | A chat model available in your region, e.g. GPT-4.1-mini if offered | Generates answers |
| Azure AI Search | Basic or higher recommended for this portal vectorization lab | Stores and retrieves chunks |
| Storage account | Standard general-purpose v2 | Holds the source documents |

Resource availability, model names, quotas, and pricing vary by region and subscription. Check the portal before deployment.

## 3. Prerequisites

- Azure subscription with permission to create resources.
- Microsoft Foundry project and a deployed chat model.
- Azure AI Search service.
- Azure Storage account and a Blob container.
- Python 3.10+.
- Azure CLI installed.
- Access to assign Azure RBAC roles.

Install / sign in:

```bash
az version
az login
az account show
```

If you have multiple subscriptions:

```bash
az account set --subscription "<SUBSCRIPTION_ID_OR_NAME>"
```

## 4. Create and index the documents (portal)

### 4.1 Upload the sample documents

1. Open **Azure Portal**: https://portal.azure.com
2. Open your Storage Account.
3. Go to **Data storage > Containers**.
4. Create a private container named `rag-documents`.
5. Upload all files from this project's `sample_docs/` folder.

The sample files contain short, fictional training notes about Azure VMs, networking, and storage. Replace them with your own PDFs or text documents for your own RAG knowledge base.

### 4.2 Create the search index with integrated vectorization

1. Open your **Azure AI Search** service in Azure Portal.
2. Open **Import data** / the vectorization import wizard (portal wording may vary).
3. Choose Azure Blob Storage as the data source.
4. Select the storage account and `rag-documents` container.
5. Configure parsing and chunking. Use the wizard's default text splitting for this beginner lab.
6. Select an available embedding model / vectorization option supported by the wizard.
7. Configure the Azure AI Search index and indexer names, for example:
   - Data source: `rag-blob-datasource`
   - Skillset: `rag-skillset`
   - Index: `azure-rag-index`
   - Indexer: `rag-indexer`
8. Review and create the objects.
9. Wait for the indexer to finish successfully.
10. Open **Search explorer** and test a query such as `What is an NSG?`.

The index must have:
- At least one searchable and retrievable text field containing document chunks.
- A searchable vector field for embeddings.
- A retrievable source URL or source metadata field if you want useful citations.
- A vector search configuration compatible with the embedding field.

**Important:** The exact wizard options and generated field names can vary. Do not assume that every index created in Search Explorer is vector-enabled. Confirm the index has a vector field and that indexing completed successfully.

Official guide: https://learn.microsoft.com/azure/search/search-get-started-portal-import-vectors

## 5. Connect Azure AI Search to the Foundry project

1. Open https://ai.azure.com/ and select your Foundry project.
2. Open **Management center** or **Project settings > Connections** (the navigation label can vary).
3. Add a new connection to your Azure AI Search service.
4. Choose the authentication method supported by your setup.
5. Give the connection a clear name, for example `rag-search-connection`.
6. Save the connection.
7. Record the connection name exactly as shown.

For keyless access, use Microsoft Entra ID / managed identity and grant the Foundry account's system-assigned managed identity the roles required by the current Foundry AI Search integration. Microsoft Learn currently lists **Search Index Data Contributor** and **Search Service Contributor** on the search service for the documented keyless setup. Follow the portal's role assignment guidance and your organization's least-privilege policy.

For a private network setup, use managed identity; the documented Foundry IQ tool does not support key-based authentication for private virtual networking.

## 6. Create the agent in Foundry (portal option)

1. In your Foundry project, open **Agents**.
2. Create a new prompt agent.
3. Select your deployed chat model.
4. Add the **Azure AI Search** tool.
5. Select the project connection created in the previous section.
6. Select the index `azure-rag-index`.
7. Set retrieval options:
   - Query type: `vector_semantic_hybrid` if supported by your index; otherwise select a supported query type such as `simple`.
   - Top K: `5`.
8. Use these agent instructions:

```text
You are an Azure learning assistant.
Answer questions using the connected Azure AI Search index.
Use retrieved document content as the primary source of truth.
If the documents do not contain the answer, say:
"I could not find that information in the connected documents."
Do not invent Azure limits, prices, regions, or configuration values.
Cite the retrieved sources in your answer whenever citations are available.
Explain technical terms in beginner-friendly language and use examples.
```

9. Save the agent.
10. Test it in the Foundry playground.

Try:
- What is an Azure virtual machine?
- Explain the difference between an NSG and Azure Firewall.
- What are the Blob access tiers?
- What is AWS Lambda? (The agent should say the indexed documents do not contain the answer.)

## 7. Run the Python client (optional)

The included Python script creates a Foundry prompt agent with the Azure AI Search tool and opens an interactive question loop.

### 7.1 Get the project endpoint

In the Foundry project overview, copy the **Project endpoint**. It resembles:

```text
https://<foundry-resource>.services.ai.azure.com/api/projects/<project-name>
```

Some Foundry resources use an `ai.azure.com` hostname. Copy the exact endpoint shown in your project; do not construct it manually.

### 7.2 Create the local environment

Linux / macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Windows PowerShell:

```powershell
py -3 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 7.3 Configure environment variables

Copy `.env.example` to `.env` and set the values:

```bash
cp .env.example .env
```

PowerShell:

```powershell
Copy-Item .env.example .env
```

Edit `.env`:

```dotenv
FOUNDRY_PROJECT_ENDPOINT=https://<resource>.services.ai.azure.com/api/projects/<project>
FOUNDRY_MODEL_DEPLOYMENT=<your-chat-model-deployment-name>
FOUNDRY_SEARCH_CONNECTION=rag-search-connection
FOUNDRY_SEARCH_INDEX=azure-rag-index
FOUNDRY_AGENT_NAME=azure-rag-teaching-agent
```

The model value must be the **deployment name**, not necessarily the catalog model name.

### 7.4 Assign permissions for local testing

The signed-in developer identity needs permission to use the Foundry project and create/run agents. Assign the appropriate Foundry role (for example, **Foundry User**) at the project scope, subject to your organization's policy.

For Azure AI Search connection creation and query access, the Foundry resource identity also needs the roles described in section 5 for keyless authentication. Your local identity may need additional permissions if you create or manage the connection/index yourself.

Then sign in:

```bash
az login
```

### 7.5 Run

```bash
python app/chat.py
```

The script:
1. Authenticates with `DefaultAzureCredential` (Azure CLI login is used locally).
2. Resolves the Azure AI Search project connection.
3. Creates a Foundry agent version with the Azure AI Search tool.
4. Sends questions to the agent.
5. Prints the answer and any URL citation annotations.
6. Leaves the agent version in Foundry so you can inspect it. Use `--delete-on-exit` if you want the script to delete the created agent version when you exit.

```bash
python app/chat.py --delete-on-exit
```

## 8. Expected demo

Question:

```text
What is the difference between an NSG and Azure Firewall?
```

Expected behavior:
- Agent calls the Azure AI Search tool.
- Search returns relevant indexed chunks.
- Model explains the difference using those chunks.
- Citations appear when source URLs are available in the index.

Exact wording depends on your uploaded documents and index schema.

## 9. Troubleshooting

| Symptom | What to check |
|---|---|
| `DefaultAzureCredential` fails | Run `az login`; verify the correct tenant and subscription |
| 401 / 403 from Foundry | Check project endpoint, tenant, Foundry role, and resource access |
| Search connection not found | Check `FOUNDRY_SEARCH_CONNECTION` spelling and ensure the connection belongs to this project |
| Index not found | Check `FOUNDRY_SEARCH_INDEX` and the selected Search service |
| Agent answers without citations | Confirm the index has retrievable source URL/title fields and the agent uses the search tool |
| Search tool fails with permission error | Check Foundry resource managed identity role assignments on the Search service |
| No relevant results | Check indexer status, source container, chunk text, vector field, embedding configuration, and query type |
| Embedding dimensions mismatch | The vector field dimensions must match the embedding model output dimensions |
| Model deployment not found | Use the deployment name from Foundry, not the model catalog label |

## 10. Cost and cleanup

Azure AI Search, model deployments, storage, and Foundry agent usage can incur charges. Review the pricing pages and your region's availability before creating resources.

When finished:
1. Delete the agent version if you no longer need it.
2. Delete the Search index, indexer, skillset, and data source if they were created only for this lab.
3. Delete the Blob container and Storage Account if they are disposable.
4. Delete the Azure AI Search and Foundry resources if they are no longer needed.

Do not delete shared or production resources.

## 11. Official references

- Foundry agent + Azure AI Search tool: https://learn.microsoft.com/azure/foundry/agents/how-to/tools/ai-search
- Azure AI Search portal vectorization quickstart: https://learn.microsoft.com/azure/search/search-get-started-portal-import-vectors
- RAG overview: https://learn.microsoft.com/azure/search/retrieval-augmented-generation-overview
- Foundry SDK overview: https://learn.microsoft.com/azure/foundry/how-to/develop/sdk-overview

## 12. What this project teaches

By completing this practical, a learner should be able to explain:

1. Why a normal LLM may not know private company documents.
2. What document chunking means.
3. What embeddings and vector search do.
4. Why Azure AI Search is used in RAG.
5. How a Foundry agent invokes a retrieval tool.
6. Why source metadata is important for citations.
7. How Microsoft Entra ID and managed identity avoid hard-coded credentials.
