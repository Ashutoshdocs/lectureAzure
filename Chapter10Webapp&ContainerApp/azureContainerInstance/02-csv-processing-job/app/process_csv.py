import csv
import json
import os
from collections import defaultdict
from pathlib import Path
from statistics import mean

INPUT = Path(os.getenv("INPUT_CSV", "/app/employees.csv"))
OUTPUT_DIR = Path(os.getenv("OUTPUT_DIR", "/output"))
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT = OUTPUT_DIR / "employee_salary_analysis.csv"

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

    total_payroll = sum(float(row["monthly_salary"]) for row in processed)
    summary = {
        "employees_processed": len(processed),
        "average_monthly_salary": round(mean(float(r["monthly_salary"]) for r in processed), 2),
        "total_monthly_payroll": round(total_payroll, 2),
        "departments": {
            dept: {
                "employee_count": len(salaries),
                "average_monthly_salary": round(mean(salaries), 2)
            }
            for dept, salaries in sorted(departments.items())
        },
        "processed_file": str(OUTPUT),
    }

    print("CSV_PROCESSING_SUMMARY=" + json.dumps(summary, indent=2), flush=True)
    print(f"Processed CSV written to {OUTPUT}", flush=True)
    print("JOB_COMPLETED_SUCCESSFULLY", flush=True)

if __name__ == "__main__":
    main()
