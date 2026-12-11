# NetLayer Lab V2.0

Educational desktop application-layer networking laboratory, extending the original CNC Application Layer Project. Preserve original authorship and obtain permission before redistribution.

## Quick start (Windows, Python 3.11)

```powershell
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python netlayer_gui.py
```

Start servers, select a protocol and run its interactive operation. Secure services start on demand. Run All exercises the original seven protocols. Network Analysis shows endpoint log events and OSI reference material. Analytics stores event metadata locally and supports CSV and offline PCAP inspection.

| Protocol | Lab port | Transport |
|---|---:|---|
| HTTP | 8080 | TCP |
| DNS | 5300 | UDP |
| FTP | 2121 | TCP |
| SMTP | 2525 | TCP |
| POP3 | 1110 | TCP |
| Telnet | 2323 | TCP |
| DHCP | 6767 | UDP |
| HTTPS | 8443 | TCP/TLS |
| FTPS | 2122 | TCP/explicit TLS |
| SSH | 2222 | TCP/SSH |
| IMAP | 1143 | TCP |
| IMAPS | 1993 | TCP/TLS |

All servers are intended for local loopback use. Demo accounts: FTP student/cnc2026; mail user1 or user2 / 1234; router admin/cisco123. Never use real credentials. Send SMTP mail before retrieving via POP3 or IMAP. TLS uses locally generated certificates; SSH pins its generated host key. Telnet and SSH router commands are simulated, DHCP does not configure the OS, IMAP is a read-only subset. Endpoint events are not packet counts. Live capture is deliberately out of scope; Npcap is not required for normal operation or offline PCAP reading.

## Optional Windows executable

Install PyInstaller and run `build_windows.ps1` using PowerShell. The output is a folder distribution; keep its contents together. The source launcher is the supported fallback. Windows packaging must be validated locally.
