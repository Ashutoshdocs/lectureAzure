# Small image: the job only uses the Python standard library
FROM python:3.12-slim

WORKDIR /app
COPY batch_job.py .

# Non-root user for good practice
RUN useradd --create-home jobuser
USER jobuser

ENV PYTHONUNBUFFERED=1 \
    INPUT_DIR=/mnt/data/input \
    OUTPUT_DIR=/mnt/data/output

# Run once and exit -> perfect fit for ACI restart policy "Never" / "OnFailure"
ENTRYPOINT ["python", "/app/batch_job.py"]
