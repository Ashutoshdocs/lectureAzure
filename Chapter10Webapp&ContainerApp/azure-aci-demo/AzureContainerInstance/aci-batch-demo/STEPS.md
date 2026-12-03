# Azure Container Instances (ACI): Batch Job Demo, Step by Step

## What you will demonstrate

| # | Demo point | Where |
|---|---|---|
| 1 | ACI runs a container **without any VM or Kubernetes cluster** | Steps 1–4 |
| 2 | A **batch job** = container that runs a task and **exits** (`--restart-policy Never`) | Step 5 |
| 3 | Watching the job: states, logs, events, exit code | Step 6 |
| 4 | **What happens when the job completes** (container stops, billing stops, output persists) | Step 7 |
| 5 | Getting the results from Azure Files | Step 8 |
| 6 | Failure handling with `OnFailure` and the exit code | Step 9 |
| 7 | Scaling out: many parallel jobs | Step 10 |
| 8 | Cleanup | Step 11 |

**The task:** the container reads 3 months of sales CSV files (1,200 orders). It works out revenue by region, product and month, then writes `summary.json`, `report_by_product.csv` and a `_SUCCESS` marker to an Azure File Share. Finally it exits with code 0.

```
 ┌──────────────┐   az acr build   ┌──────────────────────┐
 │ app/ (code + │ ───────────────► │ Azure Container      │
 │  Dockerfile) │                  │ Registry (image)     │
 └──────────────┘                  └──────────┬───────────┘
                                              │ pull
 ┌──────────────┐   mount /mnt/data  ┌────────▼───────────┐
 │ Azure File   │ ◄────────────────► │ ACI container group│  runs → exits (code 0)
 │ Share        │  input/  output/   │ restartPolicy=Never│  → state "Terminated"
 └──────────────┘                    └────────────────────┘  → billing stops
```

---

## Prerequisites

* An Azure subscription with permission to create resources
* **Azure CLI** 2.50 or newer (`az version`). The easiest option is **Azure Cloud Shell (Bash)**, which already has everything.
* Docker is **not** needed. The image is built inside Azure with `az acr build`.

Upload this folder to Cloud Shell (Upload button, then `unzip aci-batch-demo.zip`) or open it locally:

```bash
cd aci-batch-demo
chmod +x scripts/*.sh
```

---

## Step 0: (Optional) Test the job locally

```bash
./scripts/run-local.sh
```
This uses Docker if it is available, and plain Python otherwise. It proves the code works before you spend money. Expected output: `sample-output/container-logs.txt`.

## Step 1: Log in and set variables

```bash
az login                       # skip in Cloud Shell
az account set --subscription "<your-subscription-id>"
source scripts/00-variables.sh
```
This picks unique names for the ACR and storage account and saves them to `scripts/.env.generated`. Every other script reads from that file.
> If you open a new terminal later, run `source scripts/.env.generated` (**not** 00-variables.sh again, which would generate new names).

## Step 2: Create the infrastructure (about 2–3 minutes)

```bash
./scripts/01-setup-infra.sh
```
This creates:
* Resource group `rg-aci-batch-demo`
* Azure Container Registry (Basic), where the image is stored
* Storage account and file share `batchdata` with `input/` and `output/` folders

## Step 3: Build and push the container image (about 1–2 minutes)

```bash
./scripts/02-build-push-image.sh
```
ACR Tasks builds `app/Dockerfile` in the cloud and stores `sales-batch-job:v1`.

## Step 4: Upload the input data

```bash
./scripts/03-upload-input.sh
```
This puts `sales_2026-09.csv`, `sales_2026-10.csv` and `sales_2026-11.csv` into `batchdata/input/`.

## Step 5: Run the batch job on ACI ⭐

```bash
./scripts/04-run-batch-job.sh
```
The important flags in `az container create`:

| Flag | Why it matters for batch |
|---|---|
| `--restart-policy Never` | Run once. When the process exits, the container is **not** restarted. |
| `--cpu 1 --memory 1.5` | You pay per second only for these resources while the container runs. |
| `--azure-file-volume-*` | Mounts the file share at `/mnt/data` so input and output **survive** after the container stops. |
| `--environment-variables` | Passes job parameters (`JOB_ID`, folders) without rebuilding the image. |
| `--no-wait` | Returns immediately; the job runs in the background. |

**Restart policies explained:**

| Policy | Behaviour | Use for |
|---|---|---|
| `Always` (default) | Restarts the container whenever it exits, forever | Web apps and services. **Wrong for batch:** the job would run again and again and keep billing. |
| `OnFailure` | Restarts only if the exit code is **not 0** | Batch jobs that should retry on errors |
| `Never` | Never restarts | One-shot batch jobs (this demo) |

> **Portal view:** open the Azure Portal, go to Resource groups → `rg-aci-batch-demo` and open the container instance. The **Containers** tab shows State, **Logs** shows stdout, and **Events** shows Pulling, Pulled and Started.

## Step 6: Monitor the job

```bash
./scripts/05-monitor-job.sh
```
You will see the state move through these stages:
```
Pending/Waiting  →  Running  →  Terminated
(image pulling)    (job working)  (process exited)
```
Then the script prints the final status, the full logs and the events.

Useful one-off commands:
```bash
az container logs   -g $RG -n $CONTAINER_NAME          # stdout of the job
az container attach -g $RG -n $CONTAINER_NAME          # live stream while it runs
az container show   -g $RG -n $CONTAINER_NAME -o table
az container list   -g $RG -o table                    # all jobs and their states
```

## Step 7: What happens once the job is completed ⭐

When `batch_job.py` returns `0`, this happens in order:

1. **The process exits with code 0.** The last log line reads `BATCH JOB COMPLETED ... exiting with code 0`.
2. **The container state becomes `Terminated`**, with `detailStatus: Completed` and `exitCode: 0`.
3. **The container group state becomes `Succeeded`.** It would be `Failed` if the exit code were not 0.
4. **There is no restart**, because the policy is `Never`. `restartCount` stays `0`, and no new "Started" event appears.
5. **The compute is released and billing stops.** ACI bills per second for vCPU and memory **only while the container runs**. A finished job costs nothing more for compute.
6. **The public IP (if any) is released**, and the container's own disk is **gone**. That is why results are written to the mounted file share.
7. **The output stays** in `batchdata/output/<JOB_ID>/`: `summary.json`, `report_by_product.csv` and `_SUCCESS`. Other systems can watch for the `_SUCCESS` file to know the job is finished.
8. **The container group object stays** in the resource group until you delete it. You can still read its **logs, exit code and events** for later checks. A stopped group costs nothing for compute, but it counts toward the subscription's container group quota, so delete finished jobs regularly (Step 11).
9. **Re-running:** `az container start -g $RG -n $CONTAINER_NAME` runs the same job again with the same settings. A *new* job usually means a new container group with a new `JOB_ID`.

See `sample-output/expected-az-container-show-after-completion.yaml` for an example of the status fields.

## Step 8: Get the results

```bash
./scripts/06-get-results.sh
```
This downloads `output/<JOB_ID>/` into `results/` and prints `summary.json`. You can also browse it in the portal under Storage account → File shares → `batchdata` → `output`. The expected content is in `sample-output/`:

* Grand total revenue: **1,614,400.00** from 1,200 rows
* Laptops make up about 70% of revenue

## Step 9: (Demo) A failing job and `OnFailure`

```bash
source scripts/.env.generated
export JOB_ID="failing-demo" CONTAINER_NAME="aci-failing-demo"
FORCE_FAIL=true RESTART_POLICY=OnFailure ./scripts/04-run-batch-job.sh
sleep 60
az container show -g $RG -n aci-failing-demo \
  --query "{state:containers[0].instanceView.currentState.state, exit:containers[0].instanceView.currentState.exitCode, restarts:containers[0].instanceView.restartCount}" -o table
```
* The job exits with **code 1**, so ACI **restarts it** and `restarts` keeps going up. This is how ACI retries a failed batch job.
* Run the same command with `RESTART_POLICY=Never` and the group ends in state **`Failed`** with exit code 1 and no retries.
* Stop the retry loop with `az container stop -g $RG -n aci-failing-demo` (or delete it).

The expected log is in `sample-output/container-logs-failed-run.txt`.

## Step 10: (Bonus) Fan-out: parallel batch jobs

```bash
./scripts/07-run-parallel-jobs.sh
az container list -g $RG --query "[].{name:name, state:instanceView.state}" -o table
```
This launches **3 container groups at once**, one per month. Each processes its slice and exits, writing to `output/month-2026-09/` and the other month folders. This is the simple ACI way to scale batch work: more containers, not bigger machines.

## Step 11: Clean up

```bash
./scripts/08-cleanup.sh          # delete finished container groups only (keeps ACR + storage)
./scripts/08-cleanup.sh all      # delete the whole resource group
```

---

## Alternative: deploy with YAML

`deploy/aci-batch-job.yaml` describes the same job declaratively. Fill in the placeholders and run:
```bash
az container create -g $RG --file deploy/aci-batch-job.yaml
```

## Approximate cost of this demo

* ACI: 1 vCPU and 1.5 GB for about 1 minute per job, which comes to well under ₹1 / $0.01 per run
* ACR Basic: billed per day while it exists, so delete it after the demo
* Storage: a few KB, which is close to free

Check current prices at https://azure.microsoft.com/pricing/details/container-instances/

## Troubleshooting

| Symptom | Fix |
|---|---|
| `MissingSubscriptionRegistration` | `az provider register -n Microsoft.ContainerInstance` |
| `InaccessibleImage` / stuck in Waiting | Check the ACR credentials and that the image tag exists (`az acr repository show-tags`) |
| `ERROR: input directory not found` in logs | Upload the input data (Step 4) and confirm the mount path `/mnt/data` |
| Name already taken (ACR or storage) | Run `export SUFFIX=<other number>; source scripts/00-variables.sh` |
| `--os-type` error | Older CLI; run `az upgrade` |
| Job keeps re-running | You used `--restart-policy Always`; use `Never` or `OnFailure` |
