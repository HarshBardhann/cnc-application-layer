# Application Layer — Implementation of the Layer and its Protocols

**Course:** Computer Network and Communications (CNC)
**Project:** Choose one OSI layer and implement it together with its protocols
**Layer chosen:** Application Layer (Layer 7 of OSI / Layer 4 of TCP-IP)
**Institution:** Shri Mata Vaishno Devi University, School of Computer Science and Engineering

---

## What this project is

Seven application-layer protocols, each implemented **from scratch on Berkeley
sockets** — a server and a matching client for every one. No web framework,
no `http.client`, no `ftplib`, `smtplib`, `poplib`, `dnspython` or `telnetlib`.
Only the Python standard library's `socket`, `struct` and `threading`.

Both of the layer's service models are covered:

| Protocol | Transport | Format | Service model | Files |
|---|---|---|---|---|
| HTTP   | TCP | text   | request / response, stateless | `http_server.py`, `http_client.py` |
| DNS    | UDP | binary | query / response, connectionless | `dns_server.py`, `dns_client.py`, `dns_message.py` |
| FTP    | TCP | text   | two connections: control + data, active **and** passive | `ftp_server.py`, `ftp_client.py` |
| SMTP   | TCP | text   | push, store-and-forward | `smtp_server.py`, `smtp_client.py` |
| POP3   | TCP | text   | pull, stateful (3 states) | `pop3_server.py`, `pop3_client.py` |
| TELNET | TCP | text   | character stream + option negotiation | `telnet_server.py`, `telnet_client.py` |
| DHCP   | UDP | binary | broadcast discovery, DORA | `dhcp_server.py`, `dhcp_client.py`, `dhcp_message.py` |

SMTP and POP3 **interoperate**: a message submitted through the SMTP server is
written to a mailbox and then genuinely retrieved through the POP3 server.

---

## How to run it

Requires Python 3.8 or newer. There is nothing to install.

```
python run_all.py
```

This starts all seven servers, runs every client demonstration in order, prints
the full protocol dialogue, and writes a transcript of each protocol into
`transcripts/`.

Other ways to run it:

```
python run_all.py http dns        only the named protocols
python run_all.py --servers       start the servers and leave them running
python http_server.py             run one server on its own
python http_client.py             run one client on its own
python dns_client.py www.cnclab.local A      ad-hoc DNS lookup
python telnet_client.py -i        a real interactive Telnet session
```

With `--servers` running you can also point ordinary tools at the servers,
which is the strongest demonstration of correctness:

```powershell
curl http://127.0.0.1:8080/index.html
curl -X POST -d "name=Harsh&roll=24bcs026" http://127.0.0.1:8080/submit
ftp -n -s:ftpcmds.txt          # see below
```

A browser opened at <http://127.0.0.1:8080/> renders the served page.

For FTP, put these lines in `ftpcmds.txt` — the Windows client uses **active mode
(PORT)**, which the server supports:

```
open 127.0.0.1 2121
user student cnc2026
ls
get readme.txt
bye
```

For DNS, Windows `nslookup` refuses to query a non-standard port, so use Node instead
(any independent resolver will do):

```powershell
node -e "const d=require('dns');const r=new d.promises.Resolver();r.setServers(['127.0.0.1:5300']);r.resolve4('www.cnclab.local').then(console.log)"
```

### Verified interoperability

| Client | Result |
|---|---|
| `curl` GET and POST | 200 OK and 201 Created; browser renders the page with CSS |
| Node.js `dns.Resolver` | A records resolved, CNAME followed, unknown name → `ENOTFOUND` |
| Windows `ftp.exe` | Logs in, lists and downloads `readme.txt` using active mode |
| our SMTP → our POP3 | message submitted over SMTP retrieved intact over POP3 |

---

## Ports

Every server uses a **high port** so the project runs without administrator
rights. The real IANA port is in brackets.

| Protocol | Port used | Real port | Transport |
|---|---|---|---|
| HTTP | 8080 | 80 | TCP |
| DNS | 5300 | 53 | UDP |
| FTP | 2121 | 21 (data 20) | TCP |
| SMTP | 2525 | 25 | TCP |
| POP3 | 1110 | 110 | TCP |
| TELNET | 2323 | 23 | TCP |
| DHCP | 6767 | 67 (client 68) | UDP |

Change them in `config.py`.

> **Not 5353 for DNS.** 5353 is the mDNS port and is normally already taken on Windows.
> The UDP servers deliberately do **not** set `SO_REUSEADDR`, so if a port is occupied the
> bind fails loudly instead of appearing to work while another process receives the
> datagrams.

---

## Layout

```
config.py            ports, zone file, DHCP pool, demo accounts
common.py            threaded TCP server base, wire logging, hex dump
dns_message.py       DNS message encoder / decoder (RFC 1035)
dhcp_message.py      DHCP message encoder / decoder (RFC 2131)
*_server.py          the seven servers
*_client.py          the seven clients
run_all.py           starts everything and captures transcripts
www/                 documents served over HTTP
ftproot/             files served over FTP
maildir/             mailboxes, written by SMTP and read by POP3
transcripts/         captured output, one file per protocol
docs/                project report
```

---

## A note on the demonstration accounts

`config.py` contains fixed usernames and passwords (`student`/`cnc2026`,
`user1`/`1234`, `admin`/`cisco123`). These are **lab fixtures for a local
demonstration**, deliberately visible so the dialogue can be followed. They are
not credentials for any real system. The Telnet server likewise exposes a
**simulated** Cisco-style command table and never executes anything on the host
operating system.
