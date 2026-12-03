FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py .
RUN mkdir -p /shared && chown -R 10001:10001 /app /shared
USER 10001
ENV PORT=8080
EXPOSE 8080
CMD ["python", "app.py"]
