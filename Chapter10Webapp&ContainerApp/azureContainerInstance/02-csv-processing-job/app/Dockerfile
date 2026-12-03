FROM python:3.12-slim
WORKDIR /app
COPY employees.csv .
COPY process_csv.py .
RUN mkdir -p /output && chown -R 10001:10001 /app /output
USER 10001
CMD ["python", "/app/process_csv.py"]
