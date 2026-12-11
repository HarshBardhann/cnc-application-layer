"""Loopback-only TLS laboratory; ephemeral certificate and key per server session."""
import ssl, tempfile, threading, datetime, ipaddress, http.client, ftplib, io, time
from pathlib import Path
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from cryptography import x509
from cryptography.x509.oid import NameOID
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
import common, config

class HTTPSHandler(BaseHTTPRequestHandler):
    def respond(self):
        body=b'NetLayer HTTPS: verified encrypted local communication\n'
        if self.command=='POST':
            try: n=int(self.headers.get('Content-Length','0')); assert 0<=n<=65536
            except (ValueError,AssertionError): self.send_error(400); return
            body=self.rfile.read(n)
        status=201 if self.command=='POST' else 200 if self.path in ('/','/index.html') else 404
        if status==404: body=b'Not found'
        self.send_response(status); self.send_header('Content-Type','text/plain'); self.send_header('Content-Length',str(len(body))); self.end_headers()
        if self.command!='HEAD': self.wfile.write(body)
        common.log('HTTPS','TX',f'{status}; TLS {self.connection.version()}')
    do_GET=do_POST=do_HEAD=respond
    def log_message(self,fmt,*args): common.log('HTTPS','RX',fmt%args)

class SecureLab:
    def __init__(self):
        self.tmp=tempfile.TemporaryDirectory(); self.http=None; self.ftp=None; self.threads=[]
        try:
            p=Path(self.tmp.name); self.cert=str(p/'cert.pem'); keyfile=str(p/'key.pem')
            key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
            name=x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,'NetLayer local lab')]); now=datetime.datetime.now(datetime.timezone.utc)
            cert=(x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key()).serial_number(x509.random_serial_number()).not_valid_before(now-datetime.timedelta(minutes=5)).not_valid_after(now+datetime.timedelta(days=7)).add_extension(x509.SubjectAlternativeName([x509.IPAddress(ipaddress.ip_address('127.0.0.1')),x509.DNSName('localhost')]),critical=False).sign(key,hashes.SHA256()))
            Path(self.cert).write_bytes(cert.public_bytes(serialization.Encoding.PEM)); Path(keyfile).write_bytes(key.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption()))
            self.context=ssl.create_default_context(cafile=self.cert); self.context.minimum_version=ssl.TLSVersion.TLSv1_2
            serverctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); serverctx.minimum_version=ssl.TLSVersion.TLSv1_2; serverctx.load_cert_chain(self.cert,keyfile)
            self.http=ThreadingHTTPServer(('127.0.0.1',8443),HTTPSHandler); self.http.socket=serverctx.wrap_socket(self.http.socket,server_side=True)
            self.launch(self.http.serve_forever)
            from pyftpdlib.handlers import TLS_FTPHandler
            from pyftpdlib.authorizers import DummyAuthorizer
            from pyftpdlib.servers import FTPServer
            from OpenSSL import SSL
            auth=DummyAuthorizer()
            for u,pw in config.FTP_USERS.items(): auth.add_user(u,pw,config.FTPROOT,perm='elrw')
            class Handler(TLS_FTPHandler):
                def on_login(self,user): common.log('FTPS','**','Authenticated '+user)
                def on_file_received(self,file): common.log('FTPS','RX','Encrypted upload completed')
                def on_file_sent(self,file): common.log('FTPS','TX','Encrypted download completed')
            Handler.authorizer=auth; Handler.certfile=self.cert; Handler.keyfile=keyfile; Handler.tls_control_required=True; Handler.tls_data_required=True
            Handler.ssl_options=SSL.OP_NO_SSLv2|SSL.OP_NO_SSLv3|SSL.OP_NO_TLSv1|SSL.OP_NO_TLSv1_1
            self.ftp=FTPServer(('127.0.0.1',2122),Handler); self.launch(lambda:self.ftp.serve_forever(timeout=.2,handle_exit=False))
            common.log('HTTPS','**','Listening on 8443'); common.log('FTPS','**','Listening on 2122')
        except Exception: self.stop(); raise
    def launch(self,fn):
        t=threading.Thread(target=fn,daemon=True); t.start(); self.threads.append(t)
    def stop(self):
        if self.ftp: self.ftp.close_all()
        if self.http:
            if self.threads: self.http.shutdown()
            self.http.server_close()
        for t in self.threads:t.join(timeout=2)
        self.tmp.cleanup()
    def https(self,method,path,body):
        c=http.client.HTTPSConnection('127.0.0.1',8443,context=self.context,timeout=5); start=time.perf_counter()
        try:
            c.connect(); tls=f'{c.sock.version()} / {c.sock.cipher()[0]}'; c.request(method,path,body=body.encode() if method=='POST' else None); r=c.getresponse(); data=r.read(65536)
            common.log('HTTPS','RX',f'{r.status} {r.reason}; verified {tls}')
            return f'{r.status} {r.reason}\nVerified certificate | {tls}\n{(time.perf_counter()-start)*1000:.1f} ms\n'+str(r.headers)+'\n'+data.decode(errors='replace')
        finally:c.close()
    def ftps(self,op,user,pw,name,path):
        if '\n' in name or '\r' in name or '/' in name or '\\' in name or name in ('.','..'):raise ValueError('Use a simple remote filename')
        with ftplib.FTP_TLS(context=self.context,timeout=8) as f:
            f.connect('127.0.0.1',2122); f.login(user,pw); f.prot_p(); tls=f'{f.sock.version()} / {f.sock.cipher()[0]}'; lines=[]
            if op=='List':f.retrlines('LIST',lines.append)
            elif op=='Upload':
                if Path(path).stat().st_size>10*1024*1024:raise ValueError('Maximum 10 MiB')
                with open(path,'rb') as src:lines.append(f.storbinary('STOR '+name,src))
            else:
                buf=io.BytesIO()
                def receive(chunk):
                    if buf.tell()+len(chunk)>10*1024*1024:raise ValueError('Maximum 10 MiB')
                    buf.write(chunk)
                lines.append(f.retrbinary('RETR '+name,receive)); Path(path).write_bytes(buf.getvalue())
            common.log('FTPS','**',op+' completed with protected data channel')
            return 'Verified certificate | '+tls+'\nPROT P (encrypted data)\n'+'\n'.join(lines)
