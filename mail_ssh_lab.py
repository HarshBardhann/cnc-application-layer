"""Read-only IMAP subset and SSH fixed-command laboratory, loopback only."""
import time
import socketserver, ssl, threading, shlex, re, imaplib, tempfile, datetime, ipaddress, socket
from pathlib import Path
import common, config

class MailHandler(socketserver.StreamRequestHandler):
    def handle(self):
        self.request.settimeout(15); user=None; selected=False; messages=[]
        def send(s): self.wfile.write(s.encode() if isinstance(s,str) else s)
        send('* OK NetLayer IMAP ready\r\n')
        while True:
            raw=self.rfile.readline(8193)
            if not raw or len(raw)>8192:return
            try: parts=shlex.split(raw.decode()); tag,cmd=parts[:2]; args=parts[2:]; cmd=cmd.upper()
            except (ValueError,UnicodeError):return
            if not re.fullmatch(r'[A-Za-z0-9]+',tag):return
            common.log(self.server.proto,'RX',cmd)
            status='OK completed'
            if cmd=='CAPABILITY':send('* CAPABILITY IMAP4rev1\r\n')
            elif cmd=='LOGOUT':send('* BYE closing\r\n'+tag+' OK logout\r\n');return
            elif cmd=='LOGIN' and len(args)==2:
                if args[0] in config.MAIL_USERS and config.MAIL_USERS[args[0]]==args[1]:user=args[0];selected=False
                else:status='NO invalid credentials'
            elif not user:status='NO authenticate first'
            elif cmd in ('SELECT','EXAMINE') and args==['INBOX']:
                messages=sorted((Path(config.MAILDIR)/user).glob('*.eml')); selected=True
                send(f'* FLAGS (\\Seen)\r\n* {len(messages)} EXISTS\r\n* 0 RECENT\r\n* OK [UIDVALIDITY 1] lab mailbox\r\n');status='OK [READ-ONLY] selected'
            elif cmd=='LIST':send('* LIST (\\HasNoChildren) "/" "INBOX"\r\n')
            elif cmd=='SEARCH' and selected and args==['ALL']:send('* SEARCH'+''.join(' '+str(i) for i in range(1,len(messages)+1))+'\r\n')
            elif cmd=='FETCH' and selected and len(args)==2 and args[0].isdigit() and args[1].upper() in ('(BODY.PEEK[])','(BODY[])'):
                n=int(args[0])
                if 1<=n<=len(messages):
                    try:
                        with messages[n-1].open('rb') as f:data=f.read(1048577)
                        if len(data)>1048576:raise ValueError('too large')
                        data=data.replace(b'\r\n',b'\n').replace(b'\n',b'\r\n');send(f'* {n} FETCH (BODY[] {{{len(data)}}}\r\n'.encode()+data+b')\r\n')
                    except (OSError,ValueError):status='NO message unavailable'
                else:status='NO invalid message number'
            elif cmd!='NOOP':status='BAD unsupported lab command'
            send(tag+' '+status+'\r\n');common.log(self.server.proto,'TX',status)

class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address=True; daemon_threads=True
    def get_request(self):
        s,a=super().get_request();s.settimeout(5)
        if getattr(self,'tls',None):
            try:s=self.tls.wrap_socket(s,server_side=True)
            except Exception:s.close();raise OSError('TLS handshake failed')
        return s,a

class SSHHandler(socketserver.BaseRequestHandler):
    def handle(self):
        import paramiko
        from telnet_server import IP_INT_BRIEF, IP_ROUTE, RUNNING_CONFIG, VERSION
        commands={'show version':VERSION,'show ip route':IP_ROUTE,'show ip interface brief':IP_INT_BRIEF,'show run':RUNNING_CONFIG,'show running-config':RUNNING_CONFIG,'help':'show version | show ip route | show ip interface brief | show run'}
        event=threading.Event(); result=[]
        class Auth(paramiko.ServerInterface):
            def check_auth_password(self,u,p):return paramiko.AUTH_SUCCESSFUL if u in config.CLI_USERS and config.CLI_USERS[u]==p else paramiko.AUTH_FAILED
            def get_allowed_auths(self,u):return 'password'
            def check_channel_request(self,k,i):return paramiko.OPEN_SUCCEEDED if k=='session' else paramiko.OPEN_FAILED_ADMINISTRATIVELY_PROHIBITED
            def check_channel_exec_request(self,ch,cmd):result.append(cmd.decode(errors='replace'));event.set();return True
        t=paramiko.Transport(self.request)
        try:
            t.add_server_key(self.server.key);t.start_server(server=Auth());ch=t.accept(8)
            if ch is not None and event.wait(8):
                cmd=result[0];common.log('SSH','RX',cmd);ch.sendall(commands.get(cmd,'Unsupported simulated command').encode());ch.send_exit_status(0 if cmd in commands else 1);ch.shutdown_write();common.log('SSH','TX','Encrypted command response')
                deadline=time.monotonic()+5
                while t.is_active() and not ch.closed and time.monotonic()<deadline:
                    time.sleep(0.05)
                ch.close()
        finally:t.close()

class ExtraLab:
    def __init__(self):
        import paramiko
        from cryptography import x509
        from cryptography.x509.oid import NameOID
        from cryptography.hazmat.primitives import hashes,serialization
        from cryptography.hazmat.primitives.asymmetric import rsa
        self.tmp=tempfile.TemporaryDirectory();self.servers=[];self.key=paramiko.RSAKey.generate(2048)
        try:
            p=Path(self.tmp.name);key=rsa.generate_private_key(public_exponent=65537,key_size=2048);name=x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,'NetLayer mail')]);now=datetime.datetime.now(datetime.timezone.utc)
            cert=x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key()).serial_number(x509.random_serial_number()).not_valid_before(now-datetime.timedelta(minutes=5)).not_valid_after(now+datetime.timedelta(days=1)).add_extension(x509.SubjectAlternativeName([x509.IPAddress(ipaddress.ip_address('127.0.0.1'))]),False).sign(key,hashes.SHA256())
            (p/'cert').write_bytes(cert.public_bytes(serialization.Encoding.PEM));(p/'key').write_bytes(key.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption()));self.context=ssl.create_default_context(cafile=str(p/'cert'));ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);ctx.minimum_version=ssl.TLSVersion.TLSv1_2;ctx.load_cert_chain(str(p/'cert'),str(p/'key'))
            for proto,port,handler in [('SSH',2222,SSHHandler),('IMAP',1143,MailHandler),('IMAPS',1993,MailHandler)]:
                s=Server(('127.0.0.1',port),handler);s.proto=proto;s.key=self.key;s.tls=ctx if proto=='IMAPS' else None;threading.Thread(target=s.serve_forever,daemon=True).start();self.servers.append(s);common.log(proto,'**',f'Listening on {port}')
        except Exception:self.stop();raise
    def stop(self):
        for s in self.servers:s.shutdown();s.server_close()
        self.servers.clear();self.tmp.cleanup()
    def execute(self,proto,user,pw,op,arg):
        if proto=='SSH':
            import paramiko
            with paramiko.SSHClient() as c:
                c.get_host_keys().add('[127.0.0.1]:2222',self.key.get_name(),self.key);c.set_missing_host_key_policy(paramiko.RejectPolicy());c.connect('127.0.0.1',2222,username=user,password=pw,look_for_keys=False,allow_agent=False,timeout=8,auth_timeout=8,banner_timeout=8);_,out,_=c.exec_command(arg,timeout=8);cipher=c.get_transport().remote_cipher;data=out.read();status=out.channel.recv_exit_status();out.channel.close();return 'Verified SSH host key | '+cipher+'\nExit status: '+str(status)+'\n'+data.decode(errors='replace')
        with (imaplib.IMAP4_SSL('127.0.0.1',1993,ssl_context=self.context,timeout=8) if proto=='IMAPS' else imaplib.IMAP4('127.0.0.1',1143,timeout=8)) as c:
            security='Verified TLS '+c.sock.version()+' / '+c.sock.cipher()[0] if proto=='IMAPS' else 'Plaintext IMAP (lab only)';c.login(user,pw);c.select('INBOX',readonly=True);_,ids=c.search(None,'ALL')
            if op=='List':return security+'\nMessage numbers: '+ids[0].decode()
            if not arg.isdigit() or int(arg)<1:raise ValueError('Enter a positive message number')
            status,data=c.fetch(arg,'(BODY.PEEK[])')
            if status!='OK':raise ValueError('Fetch failed')
            return security+'\n'+b'\n'.join(x[1] for x in data if isinstance(x,tuple)).decode(errors='replace')
