# Application Layer Lab 

**Application Layer Protocol Studio | Computer Network and Communications**

![Python](https://img.shields.io/badge/Python-3.11-blue) ![Protocols](https://img.shields.io/badge/Protocol%20variants-12-blue) ![Database](https://img.shields.io/badge/Database-SQLite-003B57) ![Release](https://img.shields.io/badge/Release-2.0-success)

An interactive desktop networking laboratory for studying application-layer protocols through real local TCP/UDP communication, secure connections, configurable client operations, communication visualization and persistent analytics.

Developed as an extension of the original CNC Application Layer Project at the School of Computer Science and Engineering, Shri Mata Vaishno Devi University (SMVDU), Katra.

> **Educational scope:** All laboratory services are intended for localhost. This is not a production network server, router emulator or live packet sniffer.

## Contents

- [Overview](#overview)
- [Features](#features)
- [Protocol coverage](#protocol-coverage)
- [Architecture](#architecture)
- [Installation](#installation)
- [Running the application](#running-the-application)
- [Protocol testing guide](#protocol-testing-guide)
- [Visualization and analytics](#visualization-and-analytics)
- [Testing and validation](#testing-and-validation)
- [Windows packaging](#windows-packaging)
- [Development history](#development-history)
- [Troubleshooting](#troubleshooting)
- [Limitations and attribution](#limitations-and-attribution)

## Overview

The original project implemented seven application-layer protocols using Python sockets, with matching clients and servers. V2.0 preserves these demonstrations while adding a unified graphical interface, interactive inputs, five additional protocol implementations or secure variants, local event visualization and SQLite-backed analytics.

The objective is to bridge networking theory and practical execution: students can observe request/response exchanges, TCP and UDP service models, authentication, file transfers, email delivery, address allocation and encrypted communication without requiring external network infrastructure.

## Features

- Dark-themed CustomTkinter desktop dashboard with scrollable protocol navigation.
- Start, stop and execute original protocol demonstrations from a single interface.
- Interactive HTTP/DNS requests, FTP transfers, SMTP composition, POP3 retrieval, Telnet commands and DHCP operations.
- HTTPS, explicit FTPS, SSH, IMAP and IMAPS laboratories.
- Live application-event logs with protocol filtering and CSV export.
- Endpoint communication timeline with pause/resume and an interactive OSI reference.
- SQLite event metadata persistence, protocol activity charts and historical filters.
- Offline PCAP/PCAPNG header inspection using Scapy.
- Automated foundation regression tests and optional Windows packaging scripts.

## Protocol coverage

All service endpoints use `127.0.0.1`. High laboratory ports avoid conflicts with privileged standard service ports.

| Protocol | Standard port(s) | Lab port | Transport | Demonstration |
|---|---:|---:|---|---|---|
| HTTP | 80 | 8080 | TCP | GET, POST, HEAD, status codes |
| DNS | 53 | 5300 | UDP | A/CNAME, NXDOMAIN |
| FTP | 21 control; 20 traditional active data | 2121 | TCP | Active/passive transfers |
| SMTP | 25 | 2525 | TCP | Local email submission and delivery |
| POP3 | 110 | 1110 | TCP | Mail listing and retrieval |
| Telnet | 23 | 2323 | TCP | Login and simulated router commands |
| DHCP | 67/68 | 6767 | UDP | DORA and lease release |
| HTTPS | 443 | 8443 | TCP/TLS | Certificate-verified HTTP |
| FTPS | 21 explicit TLS | 2122 | TCP/TLS | Encrypted FTP control/data |
| SSH | 22 | 2222 | TCP/SSH | Authenticated command execution (fixed demo commands) |
| IMAP | 143 | 1143 | TCP | Read-only mailbox access |
| IMAPS | 993 | 1993 | TCP/TLS | Encrypted mailbox access |

DNS also supports TCP in real deployments; this lab implements UDP DNS. FTP data connections use dynamically negotiated ports. The DHCP lab exchanges messages over loopback rather than configuring a real network adapter.

## Architecture

```mermaid
flowchart TD
    U[User] --> G[CustomTkinter GUI]
    G --> R[Original demo runner]
    G --> I[Interactive clients]
    G --> S[Secure and mail/SSH labs]
    R --> N[Local TCP/UDP servers]
    I --> N
    S --> T[Local TLS and SSH services]
    N --> E[Thread-safe application event stream]
    T --> E
    E --> G
    E --> V[Timeline and OSI explorer]
    E --> D[(SQLite event metadata)]
    D --> A[Analytics and CSV export]
    P[Existing PCAP file] --> A
    N --> F[Web files, FTP files, mailboxes]
    T --> F
```

The diagram describes logical components, not physical network topology. Background worker threads execute network operations; the GUI polls event and result queues to update its display. Original protocol clients and servers use socket-based implementations; newer interactive clients also use standard-library protocol clients where appropriate. TLS and SSH use established cryptographic libraries rather than custom cryptography.

### Technology stack

| Component | Technology |
|---|---|
| Language | Python 3.11 (local validation environment) |
| Networking | socket, struct, socketserver, threading |
| GUI | CustomTkinter, Tkinter/ttk |
| Secure services | ssl, cryptography, pyOpenSSL, pyftpdlib, Paramiko |
| Storage | sqlite3, local filesystem |
| Offline capture inspection | Scapy |
| Testing | unittest |
| Optional distribution | PyInstaller |

### Repository structure

```text
cnc-application-layer/
├── netlayer_gui.py          # Desktop application entry point
├── config.py                # Original ports, accounts and lab configuration
├── common.py                # Shared helpers and event logging
├── run_all.py               # Original demonstration orchestration
├── interactive_clients.py   # Configurable GUI client operations
├── http_client.py / http_server.py
├── dns_client.py / dns_server.py / dns_message.py
├── ftp_client.py / ftp_server.py
├── smtp_client.py / smtp_server.py
├── pop3_client.py / pop3_server.py
├── telnet_client.py / telnet_server.py
├── dhcp_client.py / dhcp_server.py / dhcp_message.py
├── secure_lab.py            # HTTPS and FTPS
├── mail_ssh_lab.py           # SSH, IMAP and IMAPS
├── visual_lab.py            # Timeline, OSI and protocol reference
├── analytics_lab.py         # SQLite, charts, offline PCAP reader
├── tests/                   # Foundation regression tests
├── www/                     # HTTP sample pages
├── ftproot/                 # FTP sample files
├── maildir/                 # Runtime mailboxes (created as needed)
├── transcripts/             # CLI demonstration transcripts
├── requirements.txt         # Consolidated dependencies
├── launch.ps1               # Windows source launcher
├── build_windows.ps1        # Optional executable build
├── RELEASE.md               # Release notes
└── README.md
```

## Installation

### Prerequisites

Windows 10/11, Python 3.11 with pip and Tkinter, Git (for cloning), and access to the repository. Internet is needed to download dependencies, not to run the local demonstrations. Npcap is not required.

### 1. Clone the correct branch

Open PowerShell in a directory where you want to keep the project:

```powershell
git clone --branch develop/netlayer-v2 https://github.com/HarshBardhann/cnc-application-layer.git
cd cnc-application-layer
```

If the repository is private, sign in with a GitHub account that has access. Alternatively, open the repository on GitHub, select `develop/netlayer-v2` in the branch selector, choose **Code → Download ZIP**, extract it and open PowerShell in the extracted project directory.

### 2. Create an isolated Python environment

```powershell
python --version
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

These commands deliberately use the virtual environment interpreter directly, so PowerShell activation is not necessary. Run subsequent commands from the repository root. If you prefer an existing configured environment, replace `.\.venv\Scripts\python.exe` with `python`.

### 3. Verify installation

```powershell
.\.venv\Scripts\python.exe -c "import tkinter, customtkinter, cryptography, paramiko, scapy; from pyftpdlib.handlers import TLS_FTPHandler; print('Dependencies OK')"
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## Running the application

```powershell
.\.venv\Scripts\python.exe netlayer_gui.py
```

1. Open **Overview / All demos**.
2. Click **Start servers** to start the seven original services.
3. Click **Run selected** to execute the original demonstration suite.
4. Select an individual protocol from the sidebar to access its interactive workspace.
5. Use the workspace-specific execution button for custom operations. Secure and additional mail/SSH services start on demand.
6. Open **Network analysis** or **Analytics** to inspect activity.
7. Click **Stop servers** before closing the application.

The overview runs the original suite, including a separate FTP authentication-failure demonstration; it does not automatically exercise all five added variants.

### Command-line alternatives

```powershell
.\.venv\Scripts\python.exe run_all.py
.\.venv\Scripts\python.exe run_all.py http dns
.\.venv\Scripts\python.exe run_all.py --servers
```

Use Ctrl+C to stop the CLI server mode. Do not run the GUI and CLI servers simultaneously on the same ports.

Individual clients can also be used with the corresponding server running:

```powershell
.\.venv\Scripts\python.exe dns_client.py www.cnclab.local A
.\.venv\Scripts\python.exe telnet_client.py -i
curl.exe http://127.0.0.1:8080/index.html
```

## Protocol testing guide

### Demonstration credentials

| Service | Username | Password |
|---|---|---|
| FTP / FTPS | `student` | `cnc2026` |
| POP3 / IMAP / IMAPS | `user1` or `user2` | `1234` |
| Telnet / SSH | `admin` | `cisco123` |

These are intentionally public lab fixtures. Never reuse real passwords or enter confidential information.

### Interactive test cases

| Protocol | Steps | Expected observation |
|---|---|---|
| HTTP | GET `/index.html`; GET `/missing.html`; HEAD `/index.html`; POST `/submit` with `name=Student` | 200, 404, headers only, 201 respectively |
| DNS | Resolve `www.cnclab.local` (A), `web.cnclab.local` (CNAME), `nosuchhost.cnclab.local` (A) | Loopback A record, alias, NXDOMAIN |
| FTP | Login; List; Download `readme.txt`; Upload a small sample file under a new remote name; repeat in Active mode | Directory listing and successful file transfer; compare SHA-256 where shown |
| SMTP | Send from `user1@cnclab.local` to `user2@cnclab.local` with a test subject/body | Local message accepted and stored |
| POP3 | Login as `user2`; List; Retrieve an existing message number | Mail listing and message content |
| Telnet | Login; run `show ip interface brief`, `enable`, `show run` | Simulated router output |
| DHCP | Obtain using MAC `00:1a:2b:3c:4d:60`, hostname `PC2`; release the actual assigned IP | DISCOVER, OFFER, REQUEST, ACK and release |
| HTTPS | GET `/index.html` using the secure workspace | Successful verified TLS connection, HTTP response and TLS details |
| FTPS | Login; List; Download `readme.txt`; Upload a sample file | Explicit TLS and protected file transfer |
| SSH | Login; execute `show ip route` or `show version` | Encrypted session and fixed router output |
| IMAP | Send SMTP mail first; login as `user2`; List and Retrieve | Read-only mailbox access |
| IMAPS | Repeat IMAP operations in IMAPS workspace | Mailbox access over verified TLS |

The DHCP pool is `192.168.50.100–192.168.50.150`, subnet mask `255.255.255.0`, gateway `192.168.50.1`, lease duration 86400 seconds. The actual assigned address depends on current leases.

For an integrated demonstration, send SMTP mail first and then retrieve it via POP3, IMAP and IMAPS. Mailbox numbering can change as messages accumulate; inspect the listing before retrieval.

### Negative tests

Try incorrect FTP/POP3 credentials, an unknown DNS name, a missing HTTP resource and an unsupported SSH command. The application should reject invalid operations or return an appropriate error rather than silently reporting success.

## Visualization and analytics

### Network analysis

Open **Network analysis** while a demonstration is running. Observe timestamped endpoint events, filter by protocol, pause/resume the timeline and explore the seven OSI layers and protocol reference.

| OSI layer | Role |
|---|---|
| 7 — Application | Protocol services and application messages |
| 6 — Presentation | Data representation and encoding |
| 5 — Session | Session coordination |
| 4 — Transport | TCP/UDP communication |
| 3 — Network | IP addressing and routing |
| 2 — Data Link | Local-link frames |
| 1 — Physical | Signals and bits |

The lower-layer explorer is educational reference material. TLS does not map uniquely to one OSI layer. TX/RX arrows describe the logging endpoint's perspective; a single network exchange may produce several log events at both endpoints. These are not packet counts or measured throughput.

### Persistent analytics

Open **Analytics**, select protocol/direction filters and click **Refresh**. Charts summarize up to the latest 5,000 matching events; the table displays up to 500. CSV export uses the matching query results. Close and reopen the GUI to confirm history persistence.

Database location on Windows:

```text
%USERPROFILE%\.netlayer-lab\events.sqlite3
```

The database stores session ID, event ID, date, time, protocol and direction, not message bodies. The live log and its separate CSV export can contain application content; use only synthetic test data and review exports before sharing.

### Offline packet inspection

In Analytics, click **Inspect PCAP** and select an existing `.pcap` or `.pcapng` file. The reader examines up to 2,000 packets and displays IP endpoints, transport ports where available, transport type and packet length. Use a capture you are authorized to inspect. Encrypted payloads are not decrypted. Live capture is intentionally excluded; no Npcap installation is necessary.

## Testing and validation

```powershell
.\.venv\Scripts\python.exe -m compileall -q mail_ssh_lab.py netlayer_gui.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

| Automated test | Purpose | Final reported result |
|---|---|---|
| `test_ftp_traversal` | FTP path traversal protection | PASS |
| `test_get` | HTTP successful GET | PASS |
| `test_http_traversal` | HTTP path traversal rejection | PASS |
| `test_invalid_length` | Invalid HTTP Content-Length rejection | PASS |
| `test_negative_length` | Negative HTTP Content-Length rejection | PASS |
| `test_repeat_offer` | DHCP repeated-offer handling | PASS |

Final local regression run: **6 tests passed**, 0.033 seconds, 11 December 2026. These tests cover foundation behavior, not the complete GUI or every secure protocol. Prior phase GUI checks were reported complete by the local tester. The final SSH cleanup change and Windows executable still require dedicated runtime verification.

For a final manual smoke test, start the original services, run the overview, execute each added protocol individually, verify analytics persistence, and stop services. Repeat SSH commands several times to check connection cleanup.

## Windows packaging

The Python source launcher is the primary supported execution path. An optional PyInstaller folder distribution can be built locally:

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install pyinstaller
.\build_windows.ps1
```

Expected output: `dist\NetLayerLab\NetLayerLab.exe`. Keep the entire `dist\NetLayerLab` folder together. If PowerShell blocks activation or scripts, use the source launch command instead. The build script is included but the executable has not been independently built or validated; check bundled assets, mailbox/file writes and secure services before distributing it.

## Development history

| Phase | Changes | Commit |
|---|---|---|
| 1 | HTTP/FTP validation, DHCP lease handling, server cleanup, thread-safe logging | `482d8db` |
| 2 | Desktop dashboard and event export | `4129645` |
| 3A | Interactive HTTP and DNS | `a56c364` |
| 3B | FTP, SMTP and POP3 workspaces | `93b463f` |
| 3C | Telnet and DHCP workspaces | `7996ca9` |
| 4A | HTTPS and FTPS | `595bed8` |
| 4B | SSH, IMAP and IMAPS | `e68ef8f` |
| 5 | Timeline, OSI explorer and protocol reference | `f722ad3` |
| 6 | SQLite analytics and offline PCAP inspection | `c04cf7f` |
| 7 | SSH cleanup improvement, scrollable sidebar, release scripts and dependencies | `d6b1109` |

Release branch: `develop/netlayer-v2`. Release source commit: `d6b1109` (before this README update). No Git tag or GitHub release publication is implied.

## Troubleshooting

| Problem | Resolution |
|---|---|
| Repository not found / permission denied | Confirm repository access and authenticate with GitHub. |
| `ModuleNotFoundError` | Install requirements using the same Python interpreter used to launch. |
| Tkinter import fails | Install a Python distribution with Tcl/Tk support. |
| Address already in use / WinError 10048 | Stop previous GUI/CLI instances and check the affected lab port. |
| Empty mailbox | Send a test message using SMTP first; verify recipient and username. |
| TLS certificate error | Use the built-in secure workspace and its local certificate trust; do not disable verification. |
| SSH connection reset | Retry after stopping/restarting the lab; final cleanup fix needs local runtime validation. |
| `No libpcap provider available` | Live capture is out of scope; this warning does not prevent ordinary lab operations or offline file reading. |
| Analytics appears empty | Generate events, choose ALL filters and click Refresh. |
| GUI controls clipped | Maximize the window and scroll the protocol sidebar. |
| EXE build or launch fails | Use `python netlayer_gui.py` from the configured environment. |

## Limitations and attribution

- The original seven protocols are educational implementations, not complete RFC-compliant production services. IMAP is a read-only subset.
- Telnet and SSH commands return simulated router information; they do not administer the host or a real router.
- DHCP uses local UDP exchanges and does not modify operating-system network settings.
- TLS uses locally generated certificates, and SSH uses a locally generated pinned host key. These are laboratory trust arrangements, not public production identities.
- Event statistics are application log counts. Live packet capture is excluded from V2.0.
- Keep services on localhost; plain HTTP, FTP, POP3 and Telnet are not encrypted.

This project builds on the original CNC Application Layer Project hosted in the [HarshBardhann/cnc-application-layer repository](https://github.com/HarshBardhann/cnc-application-layer). Original authorship and academic attribution must be preserved. The original archive did not include an explicit license; obtain the rights holder's permission before redistribution or public publication. Third-party dependencies retain their respective licenses.

---

**NetLayer Lab V2.0 — Learn application-layer networking through practical local communication.**
