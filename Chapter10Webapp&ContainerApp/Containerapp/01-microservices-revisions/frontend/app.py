from flask import Flask
import os, socket, requests
app=Flask(__name__)
@app.get("/health")
def health(): return {"status":"healthy","version":os.getenv("APP_VERSION","v1")}
@app.get("/")
def home():
    version=os.getenv("APP_VERSION","v1")
    try:
        r=requests.get(os.environ["BACKEND_URL"]+"/api/message",timeout=5)
        r.raise_for_status()
        b=r.json()
        msg=b["message"]+"; backend replica="+b["hostname"]
    except Exception as e:
        msg="Backend request failed: "+str(e)
    return ("<html><body style='font:18px Arial;max-width:760px;margin:50px auto'>"
            "<h1>Azure Container Apps microservices</h1>"
            "<h2>Frontend revision: "+version+"</h2>"
            "<p>Frontend replica: "+socket.gethostname()+"</p>"
            "<h2>Internal API response</h2><p>"+msg+"</p>"
            "<p>Backend uses internal ingress; only the frontend is public.</p>"
            "<p>Refresh after enabling traffic splitting to observe v1 and v2.</p></body></html>")
