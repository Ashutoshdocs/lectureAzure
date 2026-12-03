# Practical 2 – ACI Run-to-Completion CSV Processing Job

## Objective

Demonstrate ACI as an on-demand container execution service, not just a place to host a website.

The container:
1. Starts from a Docker image.
2. Reads `employees.csv`.
3. Calculates employee count, average salary, monthly payroll, and department-level averages.
4. Writes an enriched CSV file to `/output/employee_salary_analysis.csv`.
5. Prints the summary to container logs.
6. Exits successfully.

The container group uses restart policy `Never`, so ACI does not restart the container after it completes.

## Architecture

```text
Azure Container Registry
          |
          | pulls image
          v
Azure Container Instance
  restartPolicy: Never
          |
          v
  Python CSV processor
          |
          +--> reads employees.csv
          +--> calculates salary statistics
          +--> writes /output/employee_salary_analysis.csv
          +--> prints summary to logs
          |
          v
      Process exits
```

## Prerequisites

- Complete Practical 1, or create an ACR and resource group separately.
- Azure CLI installed and logged in.
- Know the ACR name created by Practical 1.

```bash
az login
az account show -o table
```

## Deploy the job

Set the registry name printed by Practical 1:

```bash
export RG="rg-aci-practicals"
export ACR="<your-acr-name>"
```

From this folder:

```bash
chmod +x scripts/*.sh
./scripts/deploy.sh
```

The script builds `employee-csv-processor:v1` in ACR and creates an ACI container group with:
- Linux container
- 1 vCPU
- 1.5 GiB memory
- Restart policy `Never`
- No public IP required

## Check job state

```bash
az container show \
  --resource-group rg-aci-practicals \
  --name aci-csv-processing-job \
  --query "{State:instanceView.state,ProvisioningState:provisioningState}" \
  -o table
```

The job may initially show `Pending` or `Running`. Run the command again until it reaches a terminal state such as `Succeeded`.

## Read processing output

```bash
az container logs \
  --resource-group rg-aci-practicals \
  --name aci-csv-processing-job
```

Look for:
- `employees_processed`
- `average_monthly_salary`
- `total_monthly_payroll`
- Department-level employee counts and average salaries
- `JOB_COMPLETED_SUCCESSFULLY`

The processed CSV is written inside the container at `/output/employee_salary_analysis.csv`. This teaching version prints its analysis to logs but does not persist the output file outside the container. For durable output, extend the practical by mounting an Azure Files share or writing the result to Blob Storage.

## Modify the input data

Edit `app/employees.csv`, then build a new image tag:

```bash
az acr build \
  --registry "$ACR" \
  --image employee-csv-processor:v2 \
  ./app
```

Update the image tag in `scripts/deploy.sh` from `v1` to `v2`, then run the deployment script again. It deletes the previous job group before creating the new one.

## Teach restart policies

- `Always`: restart the container when it exits; suitable for long-running services.
- `OnFailure`: restart when the process fails.
- `Never`: do not restart after the process exits; useful for run-to-completion tasks.

Discuss why this workload does not need an HTTP endpoint or a public IP address.

## Troubleshooting

| Issue | What to check |
|---|---|
| `InaccessibleImage` | ACR name, image tag, registry credentials |
| Job still running | Inspect logs and wait for processing to finish |
| Job failed | Read container logs and instance view |
| CSV parsing error | Confirm headers and numeric values in `employees.csv` |

Diagnostics:

```bash
az container show -g rg-aci-practicals -n aci-csv-processing-job -o json
az container logs -g rg-aci-practicals -n aci-csv-processing-job
```

## Cleanup

Delete only this job group:

```bash
./scripts/cleanup-job.sh
```

After all practicals are complete, delete the shared resource group and ACR:

```bash
az group delete --name rg-aci-practicals --yes --no-wait
```

## Discussion questions

1. Why does this workload not need a public IP?
2. What does restart policy `Never` mean?
3. How can we inspect the output after the process exits?
4. Why is ACI useful for short-lived data-processing tasks?
5. When would Azure Container Apps Jobs be a better choice?
6. What would we change to persist the output in Azure Blob Storage?
