from flask import Flask, jsonify
import socket
app=Flask(__name__)
@app.get("/health")
def health(): return {"status":"healthy"}
@app.get("/api/message")
def message(): return jsonify(message="Hello from the internal API", hostname=socket.gethostname())
