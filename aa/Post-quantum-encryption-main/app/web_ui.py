"""
Flask web server for chat UI.
Serves the web interface and connects to WebSocket server.
"""
import argparse
import os

from flask import Flask, render_template, request

# Resolve paths relative to this file's location (app/).
# templates/ and static/ sit one level up at the project root.
_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

app = Flask(
    __name__,
    template_folder=os.path.join(_ROOT, "templates"),
    static_folder=os.path.join(_ROOT, "static"),
)


@app.route("/")
def index():
    """Serve the chat interface."""
    username = request.args.get("username", "Anonymous")
    server_url = request.args.get("server", "ws://localhost:8080")
    return render_template("chat.html", username=username, server_url=server_url)


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description="PCQ Messenger Web UI")
    parser.add_argument("--host", default="0.0.0.0", help="Host to bind to")
    parser.add_argument("--port", type=int, default=5000, help="Web UI port")
    args = parser.parse_args()

    print(f"[+] Starting web UI on http://{args.host}:{args.port}")
    print(
        f"[+] Access at: http://localhost:{args.port}/"
        f"?username=YourName&server=ws://localhost:8080"
    )

    app.run(host=args.host, port=args.port, debug=False)


if __name__ == "__main__":
    main()
