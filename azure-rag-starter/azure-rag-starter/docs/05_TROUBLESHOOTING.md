# 05 — Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| `403 Forbidden` from AI Search in the app | Role missing or not propagated; API access control set to *API keys* only | Assign **Search Index Data Reader** to your user; set *Keys → API access control → Both*; wait 10 min; re-run `az login` |
| `401` / `PermissionDenied` from Azure OpenAI | Missing **Cognitive Services OpenAI User** | Assign it on the Foundry resource to your user (and to the Search identity for the indexer) |
| Indexer fails: *could not access blob* | Search MI lacks **Storage Blob Data Reader** | Add role row 1, then **Reset** + **Run** the indexer |
| Indexer fails: *embedding skill … 401/403* | Search MI lacks OpenAI role | Add role row 2, re-run indexer |
| Wizard doesn't list the embedding model | Different region / unsupported model / Foundry resource not visible | Use same region; deploy `text-embedding-3-small`; refresh the wizard |
| Search explorer returns 0 results | Indexer hasn't run or file is empty/scanned image | Check indexer status; for scanned PDFs enable OCR in the wizard |
| App error: `Unknown field 'chunk'` | Index uses different field names | Edit `FIELD_*` values in `src/config.py` |
| App error about `semantic configuration` | `SEARCH_USE_SEMANTIC=true` but no semantic config | Set it to `false`, or enable semantic ranker and re-run the wizard |
| `DefaultAzureCredential failed` | Not signed in | `az login` (and `az account set --subscription <id>`) |
| Agent answers without citations / from general knowledge | Tool not attached or instructions too loose | Re-check *Knowledge* section shows the index; keep instruction rule #1 and #2 |
| Agent tool error *unauthorized* | Project MI lacks search roles (Entra connection) | Add role row 7, or switch connection to API key |
| `429 Too Many Requests` | Model deployment TPM too low | Raise TPM on the deployment or retry later |

Run `python scripts/check_setup.py` — it checks each piece separately and tells you which one fails.
