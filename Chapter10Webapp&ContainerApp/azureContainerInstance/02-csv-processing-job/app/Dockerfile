FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY employees.csv .
COPY process_csv.py .
RUN mkdir -p /output && chown -R 10001:10001 /app /output
USER 10001
ENV INPUT_CSV=/app/employees.csv
ENV OUTPUT_DIR=/output
CMD ["python", "/app/process_csv.py"]
