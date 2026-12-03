import csv
import json
import os
import time
from collections import defaultdict
from pathlib import Path
from statistics import mean

from azure.identity import DefaultAzureCredential
from azure.storage.blob import BlobServiceClient, ContentSettings

INPUT = Path(os.getenv("INPUT_CSV", "/app/employees.csv"))
OUTPUT_DIR = Path(os.getenv("OUTPUT_DIR", "/output"))
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT = OUTPUT_DIR / "employee_salary_analysis.csv"

STORAGE_ACCOUNT_URL = os.getenv("STORAGE_ACCOUNT_URL", "")
BLOB_CONTAINER = os.getenv("BLOB_CONTAINER", "processed-results")
BLOB_NAME = os.getenv("BLOB_NAME", "employee_salary_analysis.csv")

def upload_to_blob(local_file: Path):
    """Upload output using the ACI system-assigned managed identity."""
    if not STORAGE_ACCOUNT_URL:
        raise RuntimeError("STORAGE_ACCOUNT_URL environment variable is required")

    credential = DefaultAzureCredential()
    service = BlobServiceClient(
        account_url=STORAGE_ACCOUNT_URL,
        credential=credential
    )
    blob = service.get_blob_client(container=BLOB_CONTAINER, blob=BLOB_NAME)

    # Role assignment propagation can take a short time after deployment.
    last_error = None
    for attempt in range(1, 13):
        try:
            with local_file.open("rb") as data:
                blob.upload_blob(
                    data,
                    overwrite=True,
                    content_settings=ContentSettings(
                        content_type="text/csv"
                    )
                )
            print(f"Uploaded result to: {STORAGE_ACCOUNT_URL}/{BLOB_CONTAINER}/{BLOB_NAME}", flush=True)
            credential.close()
            return
        except Exception as exc:
            last_error = exc
            print(f"Blob upload attempt {attempt}/12 failed: {exc}", flush=True)
            if attempt < 12:
                time.sleep(10)

    credential.close()
    raise RuntimeError(f"Could not upload CSV to Blob Storage: {last_error}")

def main():
    print(f"Starting CSV processing: {INPUT}", flush=True)
    with INPUT.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))

    if not rows:
        raise SystemExit("Input CSV has no data rows")

    departments = defaultdict(list)
    processed = []
    for row in rows:
        salary = float(row["monthly_salary"])
        experience = int(row["years_experience"])
        department = row["department"].strip()
        departments[department].append(salary)
        processed.append({
            "employee_id": row["employee_id"],
            "name": row["name"],
            "department": department,
            "monthly_salary": f"{salary:.2f}",
            "years_experience": experience,
            "annual_salary": f"{salary * 12:.2f}",
        })

    with OUTPUT.open("w", newline="", encoding="utf-8") as handle:
        fields = ["employee_id", "name", "department", "monthly_salary",
                  "years_experience", "annual_salary"]
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(processed)

    summary = {
        "employees_processed": len(processed),
        "average_monthly_salary": round(mean(float(r["monthly_salary"]) for r in processed), 2),
        "total_monthly_payroll": round(sum(float(r["monthly_salary"]) for r in processed), 2),
        "departments": {
            dept: {
                "employee_count": len(salaries),
                "average_monthly_salary": round(mean(salaries), 2)
            }
            for dept, salaries in sorted(departments.items())
        },
        "local_output_file": str(OUTPUT),
    }

    print("CSV_PROCESSING_SUMMARY=" + json.dumps(summary, indent=2), flush=True)
    print(f"Local processed CSV written to {OUTPUT}", flush=True)

    upload_to_blob(OUTPUT)
    print("JOB_COMPLETED_SUCCESSFULLY", flush=True)

if __name__ == "__main__":
    main()
