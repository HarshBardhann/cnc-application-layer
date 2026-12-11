"""
FTP server (RFC 959) - the classic TWO-CONNECTION protocol.

  * control connection : commands and 3-digit replies, stays open
  * data connection    : opened per transfer, carries only file bytes

BOTH data-transfer modes are implemented:

  * PASSIVE (PASV) - the server opens a listening socket on an ephemeral port
    and tells the client where to connect.  Used by clients behind NAT.
  * ACTIVE  (PORT) - the client opens the listening socket and the server
    connects out to it.  This is the original RFC 959 behaviour and is what
    the Windows ftp.exe client uses by default.

Commands: USER PASS SYST FEAT OPTS TYPE PWD CWD PASV PORT LIST NLST RETR
          STOR SIZE DELE NOOP QUIT
"""

import os, socket, threading
import config
from common import TCPServer, log, recv_line, send_line


class FTPServer(TCPServer):
    proto = "FTP"

    def handle(self, conn, addr):
        state = {"user": None, "auth": False, "cwd": "/", "type": "A",
                 "data_sock": None,     # passive: our listening socket
                 "data_addr": None}     # active: where to connect out to
        send_line(conn, "FTP", "220 CNC Application Layer FTP service ready")

        while True:
            line = recv_line(conn)
            if not line:
                break
            log("FTP", "RX", line if not line.upper().startswith("PASS")
                else "PASS ********")
            cmd, _, arg = line.partition(" ")
            cmd, arg = cmd.upper(), arg.strip()

            if cmd == "USER":
                state["user"] = arg
                send_line(conn, "FTP", "331 User name okay, need password")

            elif cmd == "PASS":
                if config.FTP_USERS.get(state["user"]) == arg:
                    state["auth"] = True
                    send_line(conn, "FTP", "230 User logged in, proceed")
                else:
                    send_line(conn, "FTP", "530 Login incorrect")

            # QUIT, and the capability commands, are legal before login - a real
            # client (Windows ftp.exe) sends OPTS/FEAT/SYST before it logs in.
            elif cmd == "QUIT":
                send_line(conn, "FTP", "221 Goodbye")
                break

            elif cmd == "OPTS":
                if arg.upper().startswith("UTF8"):
                    send_line(conn, "FTP", "200 UTF8 set to on")
                else:
                    send_line(conn, "FTP", f"501 Option '{arg}' not understood")

            elif not state["auth"] and cmd not in ("SYST", "FEAT", "NOOP"):
                send_line(conn, "FTP", "530 Please login with USER and PASS")

            elif cmd == "SYST":
                send_line(conn, "FTP", "215 UNIX Type: L8")

            elif cmd == "FEAT":
                conn.sendall(b"211-Features:\r\n PASV\r\n PORT\r\n SIZE\r\n UTF8\r\n211 End\r\n")
                log("FTP", "TX", "211 Features: PASV PORT SIZE UTF8")

            elif cmd == "TYPE":
                state["type"] = arg.upper()
                kind = "ASCII" if arg.upper().startswith("A") else "BINARY"
                send_line(conn, "FTP", f"200 Type set to {arg.upper()} ({kind})")

            elif cmd == "PWD":
                send_line(conn, "FTP", f'257 "{state["cwd"]}" is the current directory')

            elif cmd == "CWD":
                target = self._resolve(arg)
                if target and os.path.isdir(target):
                    state["cwd"] = "/" + os.path.relpath(target, config.FTPROOT).replace("\\", "/")
                    state["cwd"] = state["cwd"].replace("/.", "")
                    send_line(conn, "FTP", "250 Directory changed")
                else:
                    send_line(conn, "FTP", "550 No such directory")

            elif cmd == "PASV":
                ds = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                ds.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                ds.bind((config.HOST, 0))
                ds.listen(1)
                ip, dport = ds.getsockname()
                state["data_sock"], state["data_addr"] = ds, None
                h = ip.replace(".", ",")
                p1, p2 = dport >> 8, dport & 0xFF
                send_line(conn, "FTP",
                          f"227 Entering Passive Mode ({h},{p1},{p2})")
                log("FTP", "**", f"data channel waiting on {ip}:{dport}")

            elif cmd == "PORT":
                # PORT h1,h2,h3,h4,p1,p2 - the client tells us where to connect
                try:
                    n = [int(x) for x in arg.split(",")]
                    dip = ".".join(str(x) for x in n[:4])
                    dport = (n[4] << 8) + n[5]
                    if len(n) != 6 or any(not 0 <= x <= 255 for x in n) or dip != addr[0] or dport < 1024:
                        raise ValueError
                except (ValueError, IndexError):
                    send_line(conn, "FTP", "501 Syntax error in PORT argument")
                    continue
                if state["data_sock"]:
                    state["data_sock"].close()
                state["data_sock"] = None
                state["data_addr"] = (dip, dport)
                log("FTP", "**", f"active mode: we will connect out to {dip}:{dport}")
                send_line(conn, "FTP", "200 PORT command successful")

            elif cmd in ("LIST", "NLST"):
                data = self._accept_data(conn, state)
                if not data:
                    continue
                send_line(conn, "FTP", "150 Opening data connection for file list")
                folder = self._resolve("")
                out = ""
                for name in sorted(os.listdir(folder)):
                    full = os.path.join(folder, name)
                    size = os.path.getsize(full)
                    flag = "d" if os.path.isdir(full) else "-"
                    out += f"{flag}rw-r--r-- 1 ftp ftp {size:>10} Dec 10 00:00 {name}\r\n"
                data.sendall(out.encode())
                data.close()
                log("FTP", "**", f"sent listing ({len(out)} bytes) on the data channel")
                send_line(conn, "FTP", "226 Transfer complete")

            elif cmd == "RETR":
                path = self._resolve(arg)
                if not path or not os.path.isfile(path):
                    send_line(conn, "FTP", "550 File not found")
                    continue
                data = self._accept_data(conn, state)
                if not data:
                    continue
                size = os.path.getsize(path)
                send_line(conn, "FTP",
                          f"150 Opening {state['type']} mode data connection for "
                          f"{arg} ({size} bytes)")
                with open(path, "rb") as f:
                    sent = 0
                    while True:
                        chunk = f.read(4096)
                        if not chunk:
                            break
                        data.sendall(chunk)
                        sent += len(chunk)
                data.close()
                log("FTP", "**", f"transferred {sent} bytes on the data channel")
                send_line(conn, "FTP", "226 Transfer complete")

            elif cmd == "STOR":
                path = self._resolve(arg)
                if not path or not os.path.isdir(os.path.dirname(path)) or os.path.isdir(path):
                    send_line(conn, "FTP", "550 Invalid destination")
                    continue
                data = self._accept_data(conn, state)
                if not data:
                    continue
                send_line(conn, "FTP", "150 Ready to receive file")
                path = self._resolve(arg)
                got = 0
                with open(path, "wb") as f:
                    while True:
                        chunk = data.recv(4096)
                        if not chunk:
                            break
                        f.write(chunk)
                        got += len(chunk)
                data.close()
                log("FTP", "**", f"stored {got} bytes into {os.path.basename(path)}")
                send_line(conn, "FTP", "226 Transfer complete")

            elif cmd == "SIZE":
                path = self._resolve(arg)
                if path and os.path.isfile(path):
                    send_line(conn, "FTP", f"213 {os.path.getsize(path)}")
                else:
                    send_line(conn, "FTP", "550 File not found")

            elif cmd == "NOOP":
                send_line(conn, "FTP", "200 NOOP ok")

            else:
                send_line(conn, "FTP", f"502 Command '{cmd}' not implemented")

    # ------------------------------------------------------------ helpers
    def _resolve(self, arg):
        """Join the argument to the ftp root, refusing to escape it."""
        rel = arg.lstrip("/\\") if arg else ""
        root = os.path.realpath(config.FTPROOT)
        full = os.path.realpath(os.path.join(root, rel))
        try:
            if os.path.commonpath([root, full]) != root:
                return None
        except ValueError:
            return None
        return full

    def _accept_data(self, conn, state):
        """
        Obtain the data connection, whichever mode the client chose.

        ACTIVE  (PORT): we connect out to the address the client gave us.
        PASSIVE (PASV): we accept on the socket we opened and advertised.
        """
        if state.get("data_addr"):                      # --- active mode
            target = state["data_addr"]
            state["data_addr"] = None
            try:
                d = socket.create_connection(target, timeout=5)
                log("FTP", "**", f"active-mode data connection made to "
                                 f"{target[0]}:{target[1]}")
                return d
            except OSError as e:
                send_line(conn, "FTP", f"425 Cannot open data connection ({e})")
                return None

        ds = state.get("data_sock")                     # --- passive mode
        if ds is None:
            send_line(conn, "FTP", "425 Use PASV or PORT first")
            return None
        state["data_sock"] = None
        ds.settimeout(5)
        try:
            data, daddr = ds.accept()
            log("FTP", "**", f"passive-mode data connection from "
                             f"{daddr[0]}:{daddr[1]}")
            return data
        except socket.timeout:
            send_line(conn, "FTP", "425 Cannot open data connection")
            return None
        finally:
            ds.close()


if __name__ == "__main__":
    FTPServer().serve_forever()
