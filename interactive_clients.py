"""Bounded raw socket requests for the local teaching laboratory."""
import socket, time, secrets, re
import config, common, dns_message as dm


def http_request(method, path, body=''):
    if method not in ('GET','HEAD','POST') or not path.startswith('/') or any(ord(c)<=32 or ord(c)>=127 for c in path):
        raise ValueError('Use GET, HEAD or POST and an ASCII path beginning with / (URL-encode spaces).')
    payload=body.encode('utf-8') if method=='POST' else b''
    if len(payload)>1048576: raise ValueError('Body exceeds 1 MiB')
    headers=f'{method} {path} HTTP/1.1\r\nHost: {config.HOST}:{config.port("HTTP")}\r\nConnection: close\r\n'
    if method=='POST': headers+=f'Content-Type: application/x-www-form-urlencoded\r\nContent-Length: {len(payload)}\r\n'
    wire=headers.encode('ascii')+b'\r\n'+payload
    start=time.monotonic(); data=bytearray()
    with socket.create_connection((config.HOST,config.port('HTTP')),timeout=5) as s:
        common.log('HTTP','TX',headers); s.sendall(wire)
        while True:
            if time.monotonic()-start>10: raise TimeoutError('HTTP deadline exceeded')
            chunk=s.recv(8192)
            if not chunk: break
            data.extend(chunk)
            if len(data)>2097152: raise ValueError('Response exceeds 2 MiB')
    head,sep,content=bytes(data).partition(b'\r\n\r\n')
    if not sep or not head.startswith(b'HTTP/'): raise ValueError('Invalid HTTP response')
    text=head.decode('iso-8859-1'); common.log('HTTP','RX',text)
    return f'{text.splitlines()[0]} | {(time.monotonic()-start)*1000:.2f} ms | {len(content)} body bytes\n\n{text}\n\n{content.decode("utf-8","replace")}'


def dns_lookup(name, kind):
    name=name.strip().rstrip('.').lower()
    if kind not in ('A','CNAME') or len(name)>253 or not all(re.fullmatch(r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?',x) for x in name.split('.')):
        raise ValueError('Enter a valid ASCII domain and A or CNAME.')
    name+='.'; ident=secrets.randbelow(65536); query=dm.build_query(ident,name,kind)
    start=time.monotonic()
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:
        s.settimeout(3); s.connect((config.HOST,config.port('DNS')))
        common.log('DNS','TX',f'{name} {kind} id={ident}'); s.send(query); data=s.recv(512)
    hdr=dm.parse_header(data)
    if hdr['id']!=ident or not hdr['qr'] or hdr['tc'] or hdr['qdcount']!=1: raise ValueError('Invalid DNS response')
    q,t,c,offset=dm.parse_question(data)
    if (q.lower(),t,c)!=(name,dm.TYPE[kind],1): raise ValueError('DNS question mismatch')
    lines=[f'{dm.RCODE.get(hdr["rcode"],hdr["rcode"])} | {(time.monotonic()-start)*1000:.2f} ms | {len(data)} bytes',f'Authoritative: {bool(hdr["aa"])} | Answers: {hdr["ancount"]}']
    for _ in range(hdr['ancount']):
        rr,offset=dm.parse_rr(data,offset); lines.append(f'{rr["name"]}  {rr["ttl"]}  IN  {rr["type"]}  {rr["value"]}')
    common.log('DNS','RX','\n'.join(lines)); return '\n'.join(lines)+'\n\nWire response (first 160 bytes):\n'+common.hexdump(data)
