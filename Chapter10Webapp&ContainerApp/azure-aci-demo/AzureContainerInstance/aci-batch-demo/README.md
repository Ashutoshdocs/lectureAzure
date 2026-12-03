# ACI Batch Job Demo

This kit runs a **batch job on Azure Container Instances**: a container that processes sales data, saves a report and then **exits**. It shows what ACI does when the job is complete.

👉 **Start with [STEPS.md](STEPS.md)**

## Folder layout

```
aci-batch-demo/
├── README.md                     ← this file
├── STEPS.md                      ← full step-by-step guide (start here)
├── app/
│   ├── batch_job.py              ← the batch task (Python, standard library only)
│   └── Dockerfile                ← container image definition
├── data/input/                   ← sample input: 3 monthly sales CSVs (1,200 orders)
├── deploy/
│   └── aci-batch-job.yaml        ← YAML (declarative) deployment of the same job
├── scripts/
│   ├── 00-variables.sh           ← names and settings (source this first)
│   ├── 01-setup-infra.sh         ← resource group, ACR, storage + file share
│   ├── 02-build-push-image.sh    ← build the image in ACR (no local Docker needed)
│   ├── 03-upload-input.sh        ← upload CSVs to the file share
│   ├── 04-run-batch-job.sh       ← ⭐ run the job on ACI (restart-policy Never)
│   ├── 05-monitor-job.sh         ← watch state → Terminated, show logs and exit code
│   ├── 06-get-results.sh         ← download the output from the file share
│   ├── 07-run-parallel-jobs.sh   ← bonus: fan out 3 jobs in parallel
│   ├── 08-cleanup.sh             ← delete finished containers, or everything
│   └── run-local.sh              ← test locally with Docker or Python
└── sample-output/                ← what a successful run produces
    ├── container-logs.txt        ← job stdout (as seen with az container logs)
    ├── container-logs-failed-run.txt
    ├── summary.json
    ├── report_by_product.csv
    ├── _SUCCESS
    └── expected-az-container-show-after-completion.yaml
```

## Quick run (Azure Cloud Shell)

```bash
cd aci-batch-demo && chmod +x scripts/*.sh
source scripts/00-variables.sh
./scripts/01-setup-infra.sh
./scripts/02-build-push-image.sh
./scripts/03-upload-input.sh
./scripts/04-run-batch-job.sh
./scripts/05-monitor-job.sh
./scripts/06-get-results.sh
./scripts/08-cleanup.sh all
```

The files in `sample-output/` come from a test run of the same job code and input data. Container paths are shown as they appear inside ACI.
