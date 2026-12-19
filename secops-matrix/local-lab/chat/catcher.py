"""Mattermost stand-in: accepts incoming-webhook POSTs and prints them. See them with ./lab.sh chat"""
import http.server
import json


class Hook(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        body = self.rfile.read(int(self.headers.get("content-length", 0))).decode(errors="replace")
        try:
            msg = json.loads(body)
            for a in msg.get("attachments", []) or [msg]:
                print(f"\n=== {a.get('title') or msg.get('text', '')}\n{a.get('text', '')}", flush=True)
        except ValueError:
            print(body, flush=True)
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"ok")

    def log_message(self, *args):
        pass


print("chat catcher listening on :8065 (Mattermost incoming-webhook format)", flush=True)
http.server.ThreadingHTTPServer(("0.0.0.0", 8065), Hook).serve_forever()
