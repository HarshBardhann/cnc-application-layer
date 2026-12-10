"""
Shared helpers: a tiny threaded TCP server base, wire logging and a hex dump.

Nothing here is protocol specific.  Every protocol module imports from this
so that all seven servers log their traffic in the same recognisable format.
"""

import socket, threading, datetime, sys, os
import config

LOCK = threading.Lock()

# ------------------------------------------------------------------ logging
COLOURS = {"RX": "<--", "TX": "-->", "**": " * "}

def log(proto, direction, text):
    """Print one line of protocol traffic.  direction is RX, TX or **."""
    stamp = datetime.datetime.now().strftime("%H:%M:%S.%f")[:-3]
    arrow = COLOURS.get(direction, direction)
    with LOCK:
        for line in str(text).replace("\r", "").split("\n"):
            print(f"{stamp}  {proto:<6} {arrow}  {line}", flush=True)

def hexdump(data, limit=160):
    """Classic offset / hex / ASCII dump - used to show real wire bytes."""
    out = []
    data = data[:limit]
    for off in range(0, len(data), 16):
        chunk = data[off:off + 16]
        hexs  = " ".join(f"{b:02x}" for b in chunk)
        text  = "".join(chr(b) if 32 <= b < 127 else "." for b in chunk)
        out.append(f"  {off:04x}  {hexs:<47}  |{text}|")
    return "\n".join(out)

# ------------------------------------------------------------- TCP server
class TCPServer:
    """
    Minimal concurrent TCP server.

    Subclasses implement handle(conn, addr).  One thread per client, which is
    the classic iterative-vs-concurrent server design discussed in the report.
    """
    proto = "TCP"

    def __init__(self, host=None, port=None):
        self.host = host or config.HOST
        self.port = port or config.port(self.proto)
        self.sock = None
        self.running = False
        self._threads = []

    # -- the socket API sequence: socket -> bind -> listen -> accept ---------
    def start(self):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.bind((self.host, self.port))
        self.sock.listen(5)
        self.running = True
        log(self.proto, "**", f"server listening on {self.host}:{self.port}")
        threading.Thread(target=self._accept_loop, daemon=True).start()

    def _accept_loop(self):
        while self.running:
            try:
                conn, addr = self.sock.accept()
            except OSError:
                break
            log(self.proto, "**", f"connection from {addr[0]}:{addr[1]}")
            t = threading.Thread(target=self._safe_handle, args=(conn, addr), daemon=True)
            t.start()
            self._threads.append(t)

    def _safe_handle(self, conn, addr):
        try:
            self.handle(conn, addr)
        except (ConnectionResetError, BrokenPipeError):
            log(self.proto, "**", "client disconnected")
        except Exception as e:
            log(self.proto, "**", f"handler error: {e!r}")
        finally:
            try: conn.close()
            except OSError: pass
            log(self.proto, "**", f"closed {addr[0]}:{addr[1]}")

    def handle(self, conn, addr):
        raise NotImplementedError

    def stop(self):
        self.running = False
        try: self.sock.close()
        except (OSError, AttributeError): pass
        log(self.proto, "**", "server stopped")

    def serve_forever(self):
        self.start()
        try:
            while True:
                threading.Event().wait(1)
        except KeyboardInterrupt:
            self.stop()

# ------------------------------------------------------- line based helpers
def recv_line(conn, maxlen=4096):
    """Read one CRLF terminated line - the unit of every text protocol here."""
    buf = b""
    while not buf.endswith(b"\n") and len(buf) < maxlen:
        ch = conn.recv(1)
        if not ch:
            break
        buf += ch
    return buf.decode("utf-8", "replace").rstrip("\r\n")

def send_line(conn, proto, text):
    conn.sendall(text.encode() + b"\r\n")
    log(proto, "TX", text)

def recv_until(conn, terminator=b"\r\n\r\n", maxlen=65536):
    buf = b""
    while terminator not in buf and len(buf) < maxlen:
        chunk = conn.recv(1024)
        if not chunk:
            break
        buf += chunk
    return buf

def ensure_dirs():
    for d in (config.WWWROOT, config.FTPROOT, config.MAILDIR, config.TRANSCR):
        os.makedirs(d, exist_ok=True)
