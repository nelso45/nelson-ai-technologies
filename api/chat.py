import json
from http.server import BaseHTTPRequestHandler


class handler(BaseHTTPRequestHandler):

    def send_json(self, status, data):
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(json.dumps(data).encode("utf-8"))

    def do_GET(self):
        self.send_json(200, {
            "success": True,
            "assistant": "Nelson AI 5.0",
            "message": "Backend is running successfully!"
        })

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", 0))

            if length > 10000:
                self.send_json(413, {"error": "Message too large."})
                return

            body = self.rfile.read(length)
            data = json.loads(body.decode("utf-8"))
            message = data.get("message", "")

            if not isinstance(message, str) or not message.strip():
                self.send_json(400, {
                    "error": "Please enter a message."
                })
                return

            self.send_json(200, {
                "success": True,
                "assistant": "Nelson AI 5.0",
                "reply": (
                    "Hello! Nelson AI's backend is connected. "
                    "Online intelligence is not connected yet."
                )
            })

        except Exception:
            self.send_json(500, {
                "error": "Server error."
            })
