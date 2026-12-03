#!/usr/bin/env python3
"""
ACI Batch Job Demo - Monthly Sales Report Generator
---------------------------------------------------
A run-to-completion batch job designed for Azure Container Instances (ACI).

What it does:
  1. Reads every CSV file in INPUT_DIR (mounted from an Azure File Share)
  2. Validates rows, aggregates revenue by region / product / month
  3. Writes a JSON summary + CSV report to OUTPUT_DIR/<JOB_ID>/
  4. Writes a _SUCCESS marker file and EXITS with code 0

Why exit matters: with --restart-policy Never (or OnFailure), ACI treats the
container exit as "job finished". The container goes to state "Terminated",
billing stops, and the results stay in the file share.

Environment variables:
  JOB_ID                   Unique id for this run (default: timestamp)
  INPUT_DIR                Folder with input CSVs        (default: /mnt/data/input)
  OUTPUT_DIR               Folder for results            (default: /mnt/data/output)
  SIMULATED_WORK_SECONDS   Extra sleep per file to mimic heavy work (default: 2)
  FORCE_FAIL               "true" to exit with code 1 (demo of OnFailure restarts)
"""
import csv
import json
import os
import sys
import time
from collections import defaultdict
from datetime import datetime, timezone


def log(msg: str) -> None:
    # stdout is captured by ACI and visible via `az container logs`
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    print(f"[{ts}] {msg}", flush=True)


def main() -> int:
    job_id = os.getenv("JOB_ID", datetime.now(timezone.utc).strftime("job-%Y%m%d-%H%M%S"))
    input_dir = os.getenv("INPUT_DIR", "/mnt/data/input")
    output_root = os.getenv("OUTPUT_DIR", "/mnt/data/output")
    work_secs = float(os.getenv("SIMULATED_WORK_SECONDS", "2"))
    force_fail = os.getenv("FORCE_FAIL", "false").lower() == "true"
    hostname = os.getenv("HOSTNAME", "local")

    started = time.time()
    log("=" * 60)
    log(f"BATCH JOB STARTED  job_id={job_id}  host={hostname}")
    log(f"input_dir={input_dir}  output_dir={output_root}")
    log("=" * 60)

    if force_fail:
        log("FORCE_FAIL=true -> simulating a failure, exiting with code 1")
        return 1

    if not os.path.isdir(input_dir):
        log(f"ERROR: input directory not found: {input_dir}")
        return 2

    files = sorted(f for f in os.listdir(input_dir) if f.lower().endswith(".csv"))
    if not files:
        log("ERROR: no CSV files found to process")
        return 3
    log(f"Found {len(files)} input file(s): {', '.join(files)}")

    by_region = defaultdict(float)
    by_product = defaultdict(float)
    by_month = defaultdict(float)
    units_by_product = defaultdict(int)
    total_rows = bad_rows = 0

    for idx, name in enumerate(files, 1):
        path = os.path.join(input_dir, name)
        log(f"[{idx}/{len(files)}] Processing {name} ...")
        file_rows = 0
        with open(path, newline="") as fh:
            for row in csv.DictReader(fh):
                total_rows += 1
                try:
                    qty = int(row["quantity"])
                    price = float(row["unit_price"])
                    revenue = qty * price
                    by_region[row["region"]] += revenue
                    by_product[row["product"]] += revenue
                    by_month[row["date"][:7]] += revenue
                    units_by_product[row["product"]] += qty
                    file_rows += 1
                except (KeyError, ValueError):
                    bad_rows += 1
        time.sleep(work_secs)  # mimic CPU-heavy work
        log(f"[{idx}/{len(files)}] Done {name}: {file_rows} valid rows")

    grand_total = sum(by_region.values())
    out_dir = os.path.join(output_root, job_id)
    os.makedirs(out_dir, exist_ok=True)

    summary = {
        "job_id": job_id,
        "executed_on": hostname,
        "completed_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "duration_seconds": round(time.time() - started, 2),
        "files_processed": files,
        "rows_total": total_rows,
        "rows_invalid": bad_rows,
        "grand_total_revenue": round(grand_total, 2),
        "revenue_by_region": {k: round(v, 2) for k, v in sorted(by_region.items())},
        "revenue_by_month": {k: round(v, 2) for k, v in sorted(by_month.items())},
        "revenue_by_product": {k: round(v, 2) for k, v in sorted(by_product.items(), key=lambda x: -x[1])},
        "units_by_product": dict(sorted(units_by_product.items())),
    }
    with open(os.path.join(out_dir, "summary.json"), "w") as fh:
        json.dump(summary, fh, indent=2)

    with open(os.path.join(out_dir, "report_by_product.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["product", "units_sold", "revenue", "share_of_total_pct"])
        for prod, rev in sorted(by_product.items(), key=lambda x: -x[1]):
            w.writerow([prod, units_by_product[prod], round(rev, 2), round(100 * rev / grand_total, 2)])

    # Marker file: downstream systems poll for this to know the job is finished
    with open(os.path.join(out_dir, "_SUCCESS"), "w") as fh:
        fh.write(summary["completed_at_utc"] + "\n")

    log("-" * 60)
    log(f"Rows processed: {total_rows} (invalid: {bad_rows})")
    log(f"Grand total revenue: {grand_total:,.2f}")
    log(f"Results written to: {out_dir}")
    log(f"BATCH JOB COMPLETED in {summary['duration_seconds']}s -> exiting with code 0")
    log("=" * 60)
    return 0


if __name__ == "__main__":
    sys.exit(main())
