# Practical 2 – Reusable ACI CSV Processor with Azure Blob Storage

## Objective

Build one reusable Docker image and use it to process many different CSV files without rebuilding the image.

- Upload input CSV files to a private Blob container.
- Start one ACI job per CSV file.
- ACI downloads the requested file using a user-assigned managed identity.
- Python processes it and uploads the result to a separate private Blob container.
- The job exits with restart policy `Never`.
- Blob output persists after the ACI job is deleted.

## Architecture

```text
Local CSV files
  employees-a.csv / employees-b.csv / ...
          |
          | upload
          v
Storage Account
  input/                       processed/
  employees-a.csv              employees-a_processed.csv
  employees-b.csv              employees-b_processed.csv
          |                           ^
          | download                  | upload
          v                           |
       ACI job A                  ACI job B
       same image                 same image
       input=employees-a.csv      input=employees-b.csv
          \                         /
           \---- ACR image v1 -----/
                     |
          User-assigned managed identity
          Storage Blob Data Contributor
```

## Prerequisites

- Azure CLI installed and logged in
- Existing Azure Container Registry (ACR), or use a registry you already have
- Permission to create Resource Groups, Storage Accounts, User Assigned Managed Identities, and role assignments
- The signed-in user needs Blob data access to upload/download input and output files. Ask an administrator for `Storage Blob Data Contributor` on the Storage Account if required.

```bash
az login
az account show -o table
```

## Step 1 – Configure names

Choose a globally unique ACR name and Storage Account name.

```bash
export RG="rg-aci-csv-demo"
export LOCATION="centralindia"
export ACR="<existing-acr-name>"
export STORAGE="<unique-lowercase-storage-name>"
```

Storage account naming rules: 3–24 characters, lowercase letters and numbers, globally unique.

## Step 2 – Create infrastructure and build the image once

```bash
chmod +x scripts/*.sh
./scripts/deploy-infrastructure.sh
```

This creates:
- StorageV2 account
- Private `input` Blob container
- Private `processed` Blob container
- User-assigned managed identity
- `Storage Blob Data Contributor` role assignment for that identity
- One reusable ACR image: `aci-csv-processor:v1`

The identity is created and granted access before any ACI job starts. This avoids starting a job before its Storage RBAC assignment exists.

The script writes resource names to `scripts/lab.env`. Keep this file for subsequent commands.

## Step 3 – Upload the first CSV

A sample input file is included at `app/employees.csv`.

```bash
./scripts/upload-csv.sh app/employees.csv employees.csv
```

Upload another file later:

```bash
./scripts/upload-csv.sh /path/to/another-employees.csv another-employees.csv
```

This changes only the Blob input data. It does not rebuild the Docker image.

The CSV must have these column headers:

```text
employee_id,name,department,monthly_salary,years_experience
```

## Step 4 – Run ACI using the same image

```bash
./scripts/run-job.sh employees.csv employees_processed.csv csv-job-001
```

Run another file with a second ACI job:

```bash
./scripts/run-job.sh another-employees.csv another-employees_processed.csv csv-job-002
```

Each job receives its input and output blob names as environment variables. Both jobs use the same ACR image version `v1`.

## Step 5 – Check job status and logs

```bash
az container show -g "$RG" -n csv-job-001 \
  --query "{State:instanceView.state,ProvisioningState:provisioningState}" -o table

az container logs -g "$RG" -n csv-job-001
```

Wait for the container state to become `Succeeded`. The logs show the input blob, summary statistics, output blob, and `JOB_COMPLETED_SUCCESSFULLY`.

Repeat with `csv-job-002` for the second CSV.

## Step 6 – Verify output files in Blob Storage

```bash
az storage blob list \
  --account-name "$STORAGE" \
  --container-name processed \
  --auth-mode login \
  --query "[].{Name:name,Size:properties.contentLength}" \
  -o table
```

Download an output:

```bash
./scripts/download-result.sh employees_processed.csv
```

Or download another result:

```bash
./scripts/download-result.sh another-employees_processed.csv
```

In Azure Portal:
1. Open the Storage Account.
2. Select **Data storage → Containers**.
3. Open `input` to see original CSV files.
4. Open `processed` to see generated output CSV files.

## Step 7 – Demonstrate that no new image is needed

For every new CSV:
1. Upload it to the `input` container.
2. Run `scripts/run-job.sh` with the new blob name and a unique ACI job name.
3. Check logs and the output Blob.

Do not run `az acr build` again unless the Python processing code or its dependencies change.

## Step 8 – Run multiple jobs

You can start separate jobs for different input files:

```bash
./scripts/run-job.sh employees.csv employees_out.csv csv-job-a
./scripts/run-job.sh another-employees.csv another_out.csv csv-job-b
```

For a classroom demonstration, run them one after another first. Then try starting separate commands in different terminals to observe independent ACI jobs. Consider subscription and regional quotas before running many jobs.

## Identity and security explanation

This project uses a **user-assigned managed identity**. It is created before ACI, and receives `Storage Blob Data Contributor` on the Storage Account. The same identity can be attached to each ACI job.

The Python code uses `ManagedIdentityCredential` and does not receive a Storage Account key or connection string.

The deployment script uses the Storage Account key only for initial private container creation. The ACI workload itself accesses Blob Storage through managed identity.

The ACR admin account is used by the deployment script to pull the private image for this teaching lab. For production, use a hardened registry authentication design and least privilege.

## Troubleshooting

| Symptom | Check |
|---|---|
| `BlobNotFound` | Upload the exact input blob name to the `input` container |
| `AuthorizationPermissionMismatch` | Check identity's `Storage Blob Data Contributor` role |
| Managed identity authentication fails | Confirm UAMI is attached and `AZURE_CLIENT_ID` matches its client ID |
| ACI cannot pull image | Check ACR name, image tag, and registry credentials |
| CSV column error | Confirm all required headers and numeric salary/experience fields |
| Output missing | Check ACI logs and wait for `Succeeded` |

Useful checks:

```bash
az identity show -g "$RG" -n id-aci-csv-job -o json
az role assignment list --scope "$(az storage account show -g "$RG" -n "$STORAGE" --query id -o tsv)" --all -o table
az container list -g "$RG" -o table
```

## Cleanup

Delete the whole practical resource group when finished:

```bash
./scripts/cleanup.sh
```

This deletes the Storage Account, Blob containers, managed identity, ACI groups and any other resources in the resource group. Download any output you want to keep first.

## Discussion questions

1. Why can the same Docker image process many CSV files?
2. What is the difference between image contents and runtime environment variables?
3. Why is the user-assigned identity created before the ACI jobs?
4. Why are separate input and output Blob containers useful?
5. What remains after an ACI job exits?
6. Why does the application not need a Storage Account key?
7. How would you schedule these jobs or trigger them when a new Blob arrives?
