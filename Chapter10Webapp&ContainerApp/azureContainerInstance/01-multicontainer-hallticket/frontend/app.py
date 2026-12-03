from flask import Flask, request, send_file, Response
from pathlib import Path
import os
import time
import uuid

app = Flask(__name__)
SHARED = Path("/shared")
REQUEST_FILE = SHARED / "request.txt"

HTML = """
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ACI Hall Ticket Generator</title>
<style>
*{box-sizing:border-box}body{font-family:Arial,sans-serif;background:linear-gradient(135deg,#102a43,#2471a3);min-height:100vh;display:grid;place-items:center;margin:0;padding:20px}
.card{background:white;border-radius:16px;padding:30px;max-width:480px;width:100%;box-shadow:0 18px 45px #0003}
h1{color:#123b5d;margin-top:0}p{color:#536575;line-height:1.5}
label{display:block;margin:16px 0 6px;font-weight:bold;font-size:13px;color:#34495e}
input{width:100%;padding:12px;border:1px solid #ccd6df;border-radius:8px;font-size:15px}
button{width:100%;padding:14px;margin-top:22px;border:0;border-radius:8px;background:#c8102e;color:white;font-weight:bold;font-size:15px;cursor:pointer}
small{display:block;margin-top:16px;color:#6b7785}
</style></head>
<body><main class="card">
<h1>Hall Ticket Generator</h1>
<p>ACI multi-container practical: the web container sends a request to a PDF sidecar through a shared volume.</p>
<form action="/generate" method="post">
<label>Candidate name</label><input name="username" required placeholder="Aarav Sharma">
<label>Batch</label><input name="batch" required placeholder="2024">
<label>Course / programme</label><input name="course" required placeholder="B.Tech Computer Science">
<button type="submit">Generate hall ticket PDF</button>
</form><small>Frontend container: Flask | Worker container: PDF sidecar</small>
</main></body></html>
"""

@app.get("/")
def home():
    return HTML

@app.get("/health")
def health():
    return {"status": "healthy", "service": "frontend"}

@app.post("/generate")
def generate():
    username = request.form.get("username", "").strip()
    batch = request.form.get("batch", "").strip()
    course = request.form.get("course", "").strip()
    if not all((username, batch, course)):
        return Response("All fields are required", status=400)

    job_id = uuid.uuid4().hex
    result_file = SHARED / f"{job_id}.pdf"
    request_file = SHARED / f"{job_id}.txt"
    request_file.write_text(f"{username}\n{batch}\n{course}\n{result_file}\n", encoding="utf-8")

    # The sidecar polls the shared directory and writes the PDF result.
    for _ in range(45):
        if result_file.exists():
            return send_file(result_file, as_attachment=True, download_name="hall_ticket.pdf")
        time.sleep(1)

    return Response("PDF generation timed out. Check ACI container logs.", status=504)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "8080")))
