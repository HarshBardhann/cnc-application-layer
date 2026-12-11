import sqlite3, csv, uuid, datetime, re
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

class Store:
    def __init__(self,path=None):
        path=Path(path or Path.home()/'.netlayer-lab'/'events.sqlite3'); path.parent.mkdir(parents=True,exist_ok=True)
        self.db=sqlite3.connect(path); self.session=uuid.uuid4().hex
        self.db.execute('CREATE TABLE IF NOT EXISTS events(session TEXT,id INTEGER,day TEXT,time TEXT,protocol TEXT,direction TEXT,PRIMARY KEY(session,id))'); self.db.commit()
    def add(self,events):
        # Metadata only: avoid persisting passwords, message bodies and other payloads.
        with self.db:
            self.db.executemany('INSERT OR IGNORE INTO events VALUES(?,?,?,?,?,?)',[(self.session,e['id'],datetime.date.today().isoformat(),e['timestamp'],e['protocol'],e['direction']) for e in events])
    def rows(self,proto='ALL',direction='ALL'):
        return self.db.execute('SELECT day,time,protocol,direction FROM events WHERE (?="ALL" OR protocol=?) AND (?="ALL" OR direction=?) ORDER BY rowid DESC LIMIT 5000',(proto,proto,direction,direction)).fetchall()
    def close(self): self.db.close()

def open_analytics(app):
    w=tk.Toplevel(app); w.title('NetLayer | Persistent analytics'); w.geometry('850x650')
    p=tk.StringVar(value='ALL'); d=tk.StringVar(value='ALL'); bar=ttk.Frame(w); bar.pack(fill='x')
    ttk.Combobox(bar,textvariable=p,values=['ALL','HTTP','HTTPS','DNS','FTP','FTPS','SMTP','POP3','TELNET','DHCP','SSH','IMAP','IMAPS'],state='readonly',width=12).pack(side='left')
    ttk.Combobox(bar,textvariable=d,values=['ALL','TX','RX','**'],state='readonly',width=8).pack(side='left')
    canvas=tk.Canvas(w,height=190,bg='#142033',highlightthickness=0); canvas.pack(fill='x')
    tree=ttk.Treeview(w,columns=('date','time','protocol','direction'),show='headings'); tree.pack(fill='both',expand=True)
    for c in tree['columns']: tree.heading(c,text=c.title()); tree.column(c,width=130)
    def refresh():
        rows=app.store.rows(p.get(),d.get()); tree.delete(*tree.get_children()); counts={}
        for row in rows:
            counts[row[2]]=counts.get(row[2],0)+1
        for row in rows[:500]: tree.insert('', 'end',values=row)
        canvas.delete('all'); peak=max(counts.values(),default=1)
        for i,(name,n) in enumerate(sorted(counts.items())):
            x=12+i*65; h=130*n/peak; canvas.create_rectangle(x,150-h,x+38,150,fill='#38bdf8',outline=''); canvas.create_text(x+19,163,text=name,fill='white'); canvas.create_text(x+19,140-h,text=str(n),fill='white')
    def export():
        path=filedialog.asksaveasfilename(parent=w,defaultextension='.csv')
        if path:
            with open(path,'w',newline='',encoding='utf-8-sig') as f:
                writer=csv.writer(f); writer.writerow(['date','time','protocol','direction']); writer.writerows(app.store.rows(p.get(),d.get()))
    ttk.Button(bar,text='Refresh',command=refresh).pack(side='left'); ttk.Button(bar,text='Export CSV',command=export).pack(side='left')
    ttk.Button(bar,text='Inspect PCAP',command=lambda:inspect_pcap(w)).pack(side='left'); ttk.Label(w,text='Latest 5,000 matching application events; table shows latest 500. No payloads stored.').pack(); refresh()

def inspect_pcap(parent):
    try: from scapy.all import PcapReader, IP, IPv6, TCP, UDP
    except ImportError: messagebox.showinfo('Optional dependency','Install scapy to inspect PCAP files.',parent=parent); return
    path=filedialog.askopenfilename(parent=parent,filetypes=[('Capture files','*.pcap *.pcapng'),('All files','*')]);
    if not path:return
    w=tk.Toplevel(parent); w.title('Actual captured packet headers'); w.geometry('850x500'); out=tk.Text(w); out.pack(fill='both',expand=True)
    try:
        with PcapReader(path) as reader:
            for i,pkt in enumerate(reader):
                if i>=2000:break
                ip=pkt.getlayer(IP) or pkt.getlayer(IPv6); tr=pkt.getlayer(TCP) or pkt.getlayer(UDP)
                if ip is not None: out.insert('end',f'{i+1} {ip.src}:{getattr(tr,"sport", "-")} -> {ip.dst}:{getattr(tr,"dport", "-")} {type(tr).__name__} {len(pkt)} bytes\n')
    except Exception as exc:out.insert('end',str(exc))
    out.configure(state='disabled')
