"""Web chat served at http://localhost (port 80).

How the pieces fit together:

  Browser  --question-->  this file (Flask)  -->  chat.py  -->  model in Azure
  Browser  <--reply-----  this file (Flask)  <--  chat.py  <--

  Flask     decides which function answers which address ("/", "/api/chat", ...).
  Waitress  is the web server that listens on the port and passes requests to Flask.
  localhost means "this computer", so nobody else on your network can open the page.
  Port 80   is the default for http, which is why the address needs no number.

To explore it in VS Code, click left of the line "for kind, value in chat.ask(...)"
to set a breakpoint, press F5, and send a message.
"""

import argparse
import json
import os
import secrets
import socket
import sys
import threading
import webbrowser

from flask import Flask, Response, jsonify, render_template, request, session, stream_with_context
from waitress import create_server

from chat import ConfigError, Conversation, create_client, explain_error, load_config

MAX_MESSAGE_CHARS = 8000


def create_app(client, deployment, config):
    """Build the website. Each @app.get / @app.post line links an address to a function."""
    app = Flask(__name__)
    # Signs the browser cookie, so a visitor cannot edit it to read another chat.
    app.secret_key = secrets.token_hex(32)
    # Only answer requests addressed to this machine.
    app.config.update(TRUSTED_HOSTS=["localhost", "127.0.0.1"], SESSION_COOKIE_SAMESITE="Strict")
    conversations = {}  # browser session id -> (Conversation, lock); lost on restart

    def current():
        """Find this browser's conversation, or start one."""
        sid = session.setdefault("sid", secrets.token_hex(16))
        if sid not in conversations:
            chat = Conversation(client, deployment, config["system_prompt"], config["max_turns"])
            conversations[sid] = (chat, threading.Lock())
        return conversations[sid]

    @app.get("/")
    def index():
        """The page itself: templates/index.html with the {{ }} parts filled in."""
        current()
        return render_template("index.html", deployment=deployment, limit=MAX_MESSAGE_CHARS)

    @app.get("/api/messages")
    def messages():
        """The data behind the "What Python sends" panel."""
        chat, _ = current()
        return jsonify(history=chat.history, next_request=chat.messages())

    @app.post("/api/chat")
    def ask():
        """Receive a question from the page and stream the reply back."""
        body = request.get_json()
        text = body.get("message") if isinstance(body, dict) else None
        if not isinstance(text, str) or not text.strip():
            return jsonify(error="Type a message first."), 400
        if len(text) > MAX_MESSAGE_CHARS:
            return jsonify(error=f"Keep messages under {MAX_MESSAGE_CHARS} characters."), 400
        chat, lock = current()

        def events():
            # One JSON object per line, sent as soon as it is ready.
            # The lock stops two questions in one chat from mixing up its history.
            if not lock.acquire(blocking=False):
                yield json.dumps({"error": "Still answering the previous message."}) + "\n"
                return
            try:
                for kind, value in chat.ask(text.strip()):
                    yield json.dumps({kind: value}) + "\n"
            except Exception as error:
                app.logger.warning("Chat request failed: %s", error)
                yield json.dumps({"error": explain_error(error)}) + "\n"
            finally:
                lock.release()

        return Response(stream_with_context(events()), mimetype="application/x-ndjson")

    @app.post("/api/reset")
    def reset():
        request.get_json()  # JSON only, so another website cannot trigger this
        conversations.pop(session.get("sid"), None)
        return jsonify(ok=True)

    return app


def port_in_use(port):
    # Ask, rather than rely on bind(): on Windows two programs can share a port.
    try:
        socket.create_connection(("localhost", port), timeout=1).close()
        return True
    except OSError:
        return False


def main():
    # 1. Read options such as --demo and --port from the command line.
    parser = argparse.ArgumentParser(description="Web chat served at http://localhost")
    parser.add_argument("--port", type=int, default=int(os.getenv("PORT", "80")))
    parser.add_argument("--demo", action="store_true", help="run without Azure")
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()

    # 2. Connect to the model. Stop with a clear message if nothing is deployed.
    try:
        client, deployment = create_client(args.demo)
    except ConfigError as error:
        sys.exit(str(error))
    # 3. Check that the port is free.
    if port_in_use(args.port):
        sys.exit(
            f"Another program is already using port {args.port} (often IIS, Apache or Skype).\n"
            "See 'Port 80 is taken' in the README, or use another port: python lab.py run --port 8080"
        )
    # 4. Build the site and open the port. 127.0.0.1 is the address behind "localhost".
    app = create_app(client, deployment, load_config())
    try:
        server = create_server(app, host="127.0.0.1", port=args.port, threads=8)
    except PermissionError:
        sys.exit(
            f"This system does not let normal users open port {args.port}.\n"
            "See 'Port 80 needs permission' in the README, or use another port: "
            "python lab.py run --port 8080"
        )

    # 5. Open the browser, then answer requests until Ctrl+C.
    url = "http://localhost" + ("" if args.port == 80 else f":{args.port}")
    print(f"Chat is running at {url}   (Ctrl+C to stop)", flush=True)
    if not args.no_browser:
        webbrowser.open(url)
    try:
        server.run()
    except KeyboardInterrupt:
        pass


# True only when this file is run directly, not when the tests import it.
if __name__ == "__main__":
    main()
