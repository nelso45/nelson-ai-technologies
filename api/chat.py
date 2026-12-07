import json
import os
import urllib.request
import urllib.error
from http.server import BaseHTTPRequestHandler

OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")
OPENAI_MODEL = "gpt-6.2-sol"

MAX_MESSAGE_LENGTH = 4000
MAX_OUTPUT_TOKENS = 500
TIMEOUT = 45

SYSTEM_INSTRUCTIONS = """
You are Nelson AI, created by Nelson AI Technologies.

Be helpful, intelligent, respectful, clear and friendly.
Give accurate answers and admit when you are unsure.
Explain difficult topics in simple language.
Do not invent facts.

This website may be used by teenagers.
Keep responses age-appropriate.
Do not provide explicit sexual content, dangerous instructions,
or encouragement of harmful behaviour.
For sensitive topics, respond carefully and supportively.
"""


def send_json(handler, status, data):
    body = json.dumps(data).encode("utf-8")

    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(body)))
    handler.send_header("Cache-Control", "no-store")
    handler.end_headers()
    handler.wfile.write(body)


def api_request(endpoint, payload):
    url = "https://api.openai.com/v1/" + endpoint

    data = json.dumps(payload).encode("utf-8")

    request = urllib.request.Request(
        url,
        data=data,
        headers={
            "Authorization": "Bearer " + OPENAI_API_KEY,
            "Content-Type": "application/json"
        },
        method="POST"
    )

    with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
        return json.loads(response.read().decode("utf-8"))


def is_flagged(text):
    result = api_request(
        "moderations",
        {
            "model": "omni-moderation-latest",
            "input": text
        }
    )

    results = result.get("results", [])
    return bool(results and results[0].get("flagged", False))


def get_ai_reply(message):
    result = api_request(
        "responses",
        {
            "model": OPENAI_MODEL,
            "instructions": SYSTEM_INSTRUCTIONS,
            "input": message,
            "max_output_tokens": MAX_OUTPUT_TOKENS
        }
    )

    parts = []

    for item in result.get("output", []):
        if item.get("type") == "message":
            for content in item.get("content", []):
                if content.get("type") == "output_text":
                    parts.append(content.get("text", ""))

    return "\n".join(parts).strip()


class handler(BaseHTTPRequestHandler):

    def do_GET(self):
        send_json(self, 200, {
            "success": True,
            "assistant": "Nelson AI 5.0",
            "message": "Nelson AI backend is running."
        })

    def do_POST(self):
        try:
            if not OPENAI_API_KEY:
                send_json(self, 500, {
                    "success": False,
                    "reply": "Nelson AI is not configured yet."
                })
                return

            length = int(self.headers.get("Content-Length", 0))

            if length <= 0 or length > 10000:
                send_json(self, 400, {
                    "success": False,
                    "reply": "Invalid message size."
                })
                return

            raw_data = self.rfile.read(length)
            data = json.loads(raw_data.decode("utf-8"))

            message = data.get("message", "")

            if not isinstance(message, str):
                send_json(self, 400, {
                    "success": False,
                    "reply": "Please enter a text message."
                })
                return

            message = message.strip()

            if not message:
                send_json(self, 400, {
                    "success": False,
                    "reply": "Please type a message first."
                })
                return

            if len(message) > MAX_MESSAGE_LENGTH:
                send_json(self, 400, {
                    "success": False,
                    "reply": "Your message is too long. Please shorten it."
                })
                return

            if is_flagged(message):
                send_json(self, 200, {
                    "success": True,
                    "reply": "I can't help with that request. Please ask me something else."
                })
                return

            reply = get_ai_reply(message)

            if not reply:
                raise RuntimeError("The AI returned an empty response.")

            if is_flagged(reply):
                reply = "I can't provide that response. Please ask me something else."

            send_json(self, 200, {
                "success": True,
                "reply": reply
            })

        except urllib.error.HTTPError as error:
            print("OpenAI HTTP error:", error.code)
            send_json(self, 502, {
                "success": False,
                "reply": "Nelson AI couldn't connect successfully. Please try again."
            })

        except Exception as error:
            print("Nelson AI error:", str(error))
            send_json(self, 500, {
                "success": False,
                "reply": "Something went wrong. Please try again."
            })
