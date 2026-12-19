import os, json, time, threading, shutil
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from scan import scan

os.chdir(Path(__file__).parent)
lock = threading.Lock()
error = ""


def refresh():
    global error
    try:
        error = ""
        scan()
    except Exception as e:
        error = str(e)
    finally:
        lock.release()


class Handler(BaseHTTPRequestHandler):
    def reply(self, data, mime="application/json"):
        self.send_response(200)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; frame-ancestors 'none'",
        )
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def allowed(self):
        # Local port forwarders can assign a different browser-facing port.
        host, _, port = self.headers.get("Host", "").partition(":")
        if host.lower() not in ("127.0.0.1", "localhost"):
            return False
        if not (
            1 <= len(port) <= 5
            and port.isascii()
            and port.isdigit()
            and 1 <= int(port) <= 65535
        ):
            return False
        if self.headers.get("Sec-Fetch-Site") != "cross-site":
            return True
        # A link from another app may open the UI, but cannot read the index.
        return (
            self.command == "GET"
            and self.path == "/"
            and self.headers.get("Sec-Fetch-Mode") == "navigate"
            and self.headers.get("Sec-Fetch-Dest") == "document"
        )

    def do_GET(self):
        if not self.allowed():
            return self.send_error(403)
        if self.path == "/":
            return self.reply(Path("index.html").read_bytes(), "text/html")
        if self.path == "/data" and Path("data.json").exists():
            return self.reply(Path("data.json").read_bytes())
        if self.path == "/status":
            return self.reply(
                json.dumps(
                    dict(
                        disk=shutil.disk_usage("C:\\"),
                        running=lock.locked(),
                        error=error,
                        version=os.stat("data.json").st_mtime_ns
                        if Path("data.json").exists()
                        else 0,
                    )
                ).encode()
            )
        self.send_error(404)

    def do_POST(self):
        if (
            not self.allowed()
            or self.path != "/refresh"
            or self.headers.get("X-Scan") != "1"
        ):
            return self.send_error(403)
        if lock.acquire(False):
            threading.Thread(target=refresh, daemon=True).start()
        self.reply(b"{}")


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", 8765), Handler)
    print("Open http://127.0.0.1:8765 in your browser.", flush=True)
    server.serve_forever()
