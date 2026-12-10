"""
HTTP/1.1 origin server  (RFC 2616 / 7230) - built directly on TCP sockets.

Implements:  GET, HEAD, POST
             status 200, 201, 400, 403, 404, 405, 505
             Content-Type negotiation by file extension
             Content-Length, Date, Server, Connection headers
             percent-decoding and directory-traversal protection
"""

import os, socket, datetime, urllib.parse, threading
import config
from common import TCPServer, log, recv_until

MIME = {".html": "text/html", ".htm": "text/html", ".css": "text/css",
        ".js": "application/javascript", ".json": "application/json",
        ".txt": "text/plain", ".png": "image/png", ".jpg": "image/jpeg",
        ".gif": "image/gif", ".ico": "image/x-icon"}

REASON = {200: "OK", 201: "Created", 400: "Bad Request", 403: "Forbidden",
          404: "Not Found", 405: "Method Not Allowed",
          505: "HTTP Version Not Supported"}


class HTTPServer(TCPServer):
    proto = "HTTP"

    def handle(self, conn, addr):
        raw = recv_until(conn, b"\r\n\r\n")
        if not raw:
            return
        head, _, rest = raw.partition(b"\r\n\r\n")
        lines = head.decode("utf-8", "replace").split("\r\n")
        for l in lines:
            log("HTTP", "RX", l)

        # ---- request line ------------------------------------------------
        try:
            method, target, version = lines[0].split()
        except ValueError:
            return self.respond(conn, 400, b"Malformed request line\n")

        if not version.startswith("HTTP/1."):
            return self.respond(conn, 505, b"Only HTTP/1.x supported\n")

        headers = {}
        for line in lines[1:]:
            if ":" in line:
                k, v = line.split(":", 1)
                headers[k.strip().lower()] = v.strip()

        if method == "POST":
            return self.do_post(conn, target, headers, rest)
        if method not in ("GET", "HEAD"):
            return self.respond(conn, 405, b"Method not allowed\n",
                                extra={"Allow": "GET, HEAD, POST"})

        # ---- resolve the path safely ------------------------------------
        path = urllib.parse.unquote(target.split("?", 1)[0])
        if path.endswith("/"):
            path += "index.html"
        full = os.path.normpath(os.path.join(config.WWWROOT, path.lstrip("/\\")))
        if not full.startswith(os.path.normpath(config.WWWROOT)):
            return self.respond(conn, 403, b"Directory traversal blocked\n")
        if not os.path.isfile(full):
            body = (b"<html><body><h1>404 Not Found</h1>"
                    + path.encode() + b" is not on this server</body></html>")
            return self.respond(conn, 404, body)

        with open(full, "rb") as f:
            body = f.read()
        ctype = MIME.get(os.path.splitext(full)[1].lower(), "application/octet-stream")
        self.respond(conn, 200, b"" if method == "HEAD" else body,
                     ctype=ctype, length=len(body))

    # ---------------------------------------------------------------- POST
    def do_post(self, conn, target, headers, already):
        n = int(headers.get("content-length", 0))
        body = already
        while len(body) < n:
            chunk = conn.recv(min(4096, n - len(body)))
            if not chunk:
                break
            body += chunk
        fields = urllib.parse.parse_qs(body.decode("utf-8", "replace"))
        log("HTTP", "**", f"POST body parsed: {fields}")
        pretty = "".join(f"<li><b>{k}</b> = {v[0]}</li>" for k, v in fields.items())
        page = (f"<html><body><h1>201 Created</h1><p>Server received your form "
                f"at {target}</p><ul>{pretty}</ul></body></html>").encode()
        self.respond(conn, 201, page)

    # ------------------------------------------------------------ response
    def respond(self, conn, code, body, ctype="text/html", length=None, extra=None):
        if length is None:
            length = len(body)
        date = datetime.datetime.utcnow().strftime("%a, %d %b %Y %H:%M:%S GMT")
        head = [f"HTTP/1.1 {code} {REASON.get(code,'Unknown')}",
                f"Date: {date}",
                "Server: CNC-AppLayer/1.0 (Python sockets)",
                f"Content-Type: {ctype}",
                f"Content-Length: {length}",
                "Connection: close"]
        for k, v in (extra or {}).items():
            head.append(f"{k}: {v}")
        for h in head:
            log("HTTP", "TX", h)
        log("HTTP", "TX", f"<{length} byte body>")
        conn.sendall(("\r\n".join(head) + "\r\n\r\n").encode() + body)


if __name__ == "__main__":
    HTTPServer().serve_forever()
