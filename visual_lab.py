"""Live endpoint event timeline and educational OSI reference."""
import tkinter as tk
from tkinter import ttk
from collections import Counter

PROTOCOLS = {'HTTP':('TCP',80,8080,'Web requests and responses'), 'HTTPS':('TCP + TLS',443,8443,'Encrypted web requests'), 'DNS':('UDP',53,5300,'Name resolution (lab A/CNAME)'), 'FTP':('TCP',21,2121,'File transfer; separate data channel'), 'FTPS':('TCP + TLS',21,2122,'Explicit TLS file transfer'), 'SMTP':('TCP',25,2525,'Mail submission and transfer'), 'POP3':('TCP',110,1110,'Mailbox retrieval'), 'IMAP':('TCP',143,1143,'Read-only mailbox subset'), 'IMAPS':('TCP + TLS',993,1993,'Encrypted mailbox access'), 'TELNET':('TCP',23,2323,'Plaintext simulated router terminal'), 'SSH':('TCP',22,2222,'Encrypted simulated router commands'), 'DHCP':('UDP','67/68',6767,'DORA address allocation on loopback')}
LAYERS=[('7 Application','HTTP, DNS, FTP, SMTP, DHCP','Application messages'),('6 Presentation','Encoding, serialization, encryption concepts','Encoded data'),('5 Session','Dialog and session management concepts','Session data'),('4 Transport','TCP / UDP','Segment / datagram'),('3 Network','IP','IP packet'),('2 Data link','Ethernet / Wi-Fi','Frame'),('1 Physical','Electrical, optical or radio signals','Bits')]

def open_visualizer(app):
    win=tk.Toplevel(app); win.title('NetLayer | Network visualization'); win.geometry('1000x680'); win.minsize(740,480)
    tabs=ttk.Notebook(win); tabs.pack(fill='both',expand=True,padx=10,pady=10)
    live=ttk.Frame(tabs); osi=ttk.Frame(tabs); ref=ttk.Frame(tabs)
    tabs.add(live,text='Live endpoint timeline'); tabs.add(osi,text='OSI explorer'); tabs.add(ref,text='Protocol reference')
    bar=ttk.Frame(live);bar.pack(fill='x',pady=6)
    selected=tk.StringVar(value='ALL'); paused=tk.BooleanVar(value=False)
    ttk.Label(bar,text='Protocol').pack(side='left'); ttk.Combobox(bar,textvariable=selected,values=['ALL']+list(PROTOCOLS),state='readonly',width=12).pack(side='left',padx=8)
    ttk.Checkbutton(bar,text='Pause',variable=paused).pack(side='left'); summary=ttk.Label(bar);summary.pack(side='right')
    ttk.Label(live,text='Actual application log events, not captured packets. TX/RX are relative to the logging endpoint; duplicate observations are possible.',wraplength=850).pack(anchor='w',pady=5)
    canvas=tk.Canvas(live,bg='#0b1220',highlightthickness=0);canvas.pack(fill='both',expand=True)
    def refresh():
        if not win.winfo_exists():return
        if not paused.get():
            events=[e for e in app.events if selected.get() in ('ALL',e['protocol'])]; counts=Counter(e['direction'] for e in events)
            summary.configure(text=f"{len(events)} events | TX {counts['TX']} | RX {counts['RX']}")
            canvas.delete('all'); w=max(canvas.winfo_width(),650); h=max(canvas.winfo_height(),300); x1=120;x2=w-100
            for x,label in [(x1,'Logging endpoint'),(x2,'Peer endpoint')]:
                canvas.create_text(x,25,text=label,fill='#e2e8f0',font=('Segoe UI',11,'bold'));canvas.create_line(x,45,x,h-10,fill='#475569',dash=(4,5))
            limit=max(1,(h-55)//38)
            for i,e in enumerate(events[-limit:]):
                y=65+i*38; d=e['direction']; color={'TX':'#38bdf8','RX':'#4ade80'}.get(d,'#94a3b8'); msg=str(e['message']).replace('\n',' ')
                maxchars=max(15,int((x2-x1)/7)-20); label=f"{e['timestamp']} {e['protocol']} {msg[:maxchars]}"; canvas.create_text((x1+x2)/2,y-10,text=label,fill=color,font=('Consolas',10))
                if d in ('TX','RX'):canvas.create_line(x1 if d=='TX' else x2,y,x2 if d=='TX' else x1,y,arrow='last',fill=color,width=2)
                else:canvas.create_line(x1,y,x2,y,fill=color,dash=(2,5))
            if not events:canvas.create_text(w/2,h/2,text='Run a protocol operation in the main window.',fill='#94a3b8')
        win.after(500,refresh)
    ttk.Label(osi,text='Conceptual OSI encapsulation — not a decoded network capture',font=('Segoe UI',13,'bold')).pack(pady=12)
    for layer,example,pdu in LAYERS:
        f=ttk.LabelFrame(osi,text=layer);f.pack(fill='x',padx=15,pady=3);ttk.Label(f,text=example).pack(side='left',padx=10,pady=5);ttk.Label(f,text=pdu).pack(side='right',padx=10)
    ttk.Label(osi,text='Sender: top to bottom  |  Receiver: bottom to top. TLS does not map uniquely to a single OSI layer. Loopback does not traverse physical Ethernet.',wraplength=800).pack(pady=10)
    tree=ttk.Treeview(ref,columns=('protocol','transport','standard','local','purpose'),show='headings');tree.pack(fill='both',expand=True)
    for col,width in [('protocol',80),('transport',110),('standard',80),('local',80),('purpose',420)]:tree.heading(col,text=col.title());tree.column(col,width=width)
    for name,values in PROTOCOLS.items():tree.insert('', 'end',values=(name,*values))
    refresh()
