import json
import sys
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

MODE = sys.argv[1] if len(sys.argv) > 1 else "healthy"
START_TIME = time.time()
BASE_HEIGHT = 2800000


class MockZebraHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(length).decode("utf-8"))
        method = body.get("method")

        if method == "getinfo":
            elapsed = int(time.time() - START_TIME)
            if MODE == "healthy":
                height = BASE_HEIGHT + (elapsed // 5)  # +1 block every 5s
                peers = 12
                errors = ""
            elif MODE == "stalled":
                height = BASE_HEIGHT  # Frozen height
                peers = 12
                errors = ""
            elif MODE == "low_peers":
                height = BASE_HEIGHT + (elapsed // 5)
                peers = 1  # Below threshold
                errors = ""
            else:
                height = BASE_HEIGHT
                peers = 12
                errors = "Simulated critical sync error"

            response = {
                "jsonrpc": "2.0",
                "id": body.get("id"),
                "result": {
                    "build": "2.0.0-mock",
                    "blocks": height,
                    "connections": peers,
                    "testnet": False,
                    "errors": errors,
                },
            }
        else:
            response = {"jsonrpc": "2.0", "id": body.get("id"), "error": {"code": -32601, "message": "Method not found"}}

        encoded = json.dumps(response).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def log_message(self, format, *args):
        return  # Keep terminal output clean


if __name__ == "__main__":
    print(f"Mock zebrad listening on 127.0.0.1:8232 [mode={MODE}]")
    HTTPServer(("127.0.0.1", 8232), MockZebraHandler).serve_forever()
