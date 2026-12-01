# 04 — Keeping a PUBLIC repository safe

This repository is public. Anyone on the internet can read every file and **every past commit**.

## Never commit
- `.env` or any file with keys, connection strings, SAS tokens, or endpoints combined with keys
- Real company / customer / employee documents (the `data/` folder is for **fictional sample data only**)
- Screenshots that show keys in the portal

`.gitignore` already excludes `.env`, `.venv/`, and common secret files. Check before every push:

```bash
git status
git diff --cached
```

## Prefer keyless auth
Use `AUTH_MODE=entra` (Microsoft Entra ID via `az login` locally, managed identity in Azure). Then there is no key to leak at all.

## If a key was pushed by mistake
1. **Rotate it immediately** in the portal (AI Search → Keys → *Regenerate*; Foundry resource → Keys and Endpoint → *Regenerate*; Storage → Access keys → *Rotate*). Deleting the commit is **not** enough — forks, caches and bots may already have it.
2. Then remove it from history (e.g. `git filter-repo`) and force-push.

## Turn on GitHub protections
Repo → **Settings → Code security**:
- ✅ **Secret scanning** and **Push protection** (blocks pushes that contain known secret formats)
- ✅ **Dependabot alerts**

## Azure-side hygiene
- Storage container `docs` stays **Private** (no anonymous access).
- Give the least-privilege roles listed in `01_AZURE_PORTAL_SETUP.md`.
- Set a **budget alert** on `rg-rag-demo` (Cost Management → Budgets).
- Delete the resource group when the demo is over.
