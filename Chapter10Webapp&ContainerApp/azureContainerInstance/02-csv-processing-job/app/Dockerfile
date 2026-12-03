FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY process_csv.py .
RUN mkdir -p /work && chown -R 10001:10001 /app /work
USER 10001
ENV WORK_DIR=/work
CMD ["python", "/app/process_csv.py"]
