import csv
import json
import os
from collections import defaultdict
from pathlib import Path
from statistics import mean

from azure.identity import ManagedIdentityCredential
from azure.storage.blob import BlobServiceClient, ContentSettings

ACCOUNT_URL = os.environ["STORAGE_ACCOUNT_URL"]
INPUT_CONTAINER = os.getenv("INPUT_CONTAINER", "input")
INPUT_BLOB = os.environ["INPUT_BLOB"]
OUTPUT_CONTAINER = os.getenv("OUTPUT_CONTAINER", "processed")
OUTPUT_BLOB = os.getenv("OUTPUT_BLOB", f"{Path(INPUT_BLOB).stem}_processed.csv")
WORK_DIR = Path(os.getenv("WORK_DIR", "/work"))
WORK_DIR.mkdir(parents=True, exist_ok=True)

def main():
    # Explicitly use the attached user-assigned managed identity.
    client_id = os.environ["AZURE_CLIENT_ID"]
    credential = ManagedIdentityCredential(client_id=client_id)
    service = BlobServiceClient(account_url=ACCOUNT_URL, credential=credential)

    input_path = WORK_DIR / Path(INPUT_BLOB).name
    output_path = WORK_DIR / Path(OUTPUT_BLOB).name

    print(f"Downloading input blob: {INPUT_CONTAINER}/{INPUT_BLOB}", flush=True)
    service.get_blob_client(INPUT_CONTAINER, INPUT_BLOB).download_blob().readinto(
        input_path.open("wb")
    )

    with input_path.open(newline="", encoding="utf-8-sig") as handle:
        rows = list(csv.DictReader(handle))
    if not rows:
        raise SystemExit("Input CSV contains no data rows")

    required = {"employee_id", "name", "department", "monthly_salary", "years_experience"}
    missing = required - set(rows[0].keys())
    if missing:
        raise ValueError(f"CSV is missing required columns: {', '.join(sorted(missing))}")

    department_salaries = defaultdict(list)
    processed = []
    for row in rows:
        salary = float(row["monthly_salary"])
        experience = int(row["years_experience"])
        department = row["department"].strip()
        department_salaries[department].append(salary)
        processed.append({
            "employee_id": row["employee_id"],
            "name": row["name"],
            "department": department,
            "monthly_salary": f"{salary:.2f}",
            "years_experience": experience,
            "annual_salary": f"{salary * 12:.2f}",
        })

    fields = [
        "employee_id", "name", "department",
        "monthly_salary", "years_experience", "annual_salary"
    ]
    with output_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(processed)

    summary = {
        "input_blob": f"{INPUT_CONTAINER}/{INPUT_BLOB}",
        "output_blob": f"{OUTPUT_CONTAINER}/{OUTPUT_BLOB}",
        "employees_processed": len(processed),
        "average_monthly_salary": round(mean(float(r["monthly_salary"]) for r in processed), 2),
        "total_monthly_payroll": round(sum(float(r["monthly_salary"]) for r in processed), 2),
        "departments": {
            dept: {
                "employee_count": len(salaries),
                "average_monthly_salary": round(mean(salaries), 2)
            }
            for dept, salaries in sorted(department_salaries.items())
        }
    }
    print("CSV_PROCESSING_SUMMARY=" + json.dumps(summary, indent=2), flush=True)

    print(f"Uploading output blob: {OUTPUT_CONTAINER}/{OUTPUT_BLOB}", flush=True)
    with output_path.open("rb") as data:
        service.get_blob_client(OUTPUT_CONTAINER, OUTPUT_BLOB).upload_blob(
            data,
            overwrite=True,
            content_settings=ContentSettings(content_type="text/csv")
        )

    print("JOB_COMPLETED_SUCCESSFULLY", flush=True)
    credential.close()

if __name__ == "__main__":
    main()
