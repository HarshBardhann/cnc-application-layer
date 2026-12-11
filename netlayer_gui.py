"""NetLayer Lab desktop front end for the existing local socket demos."""
import csv
import queue
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox
from collections import deque, Counter
import customtkinter as ctk
import common, config, run_all
import interactive_clients as ic
from secure_lab import SecureLab
from mail_ssh_lab import ExtraLab
from visual_lab import open_visualizer
from analytics_lab import Store, open_analytics

ctk.set_appearance_mode('dark')
ctk.set_default_color_theme('blue')

class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title('NetLayer Lab V2.0 | Application Layer Studio')
        self.geometry('1200x760'); self.minsize(900,600)
        self.configure(fg_color='#0b1220')
        self.extra=None; self.secure=None; self.servers=[]; self.busy=False; self.closing=False
        self.workspace_results=queue.Queue(); self.results=queue.Queue(); self.cursor=0; self.events=deque(maxlen=10000)
        self.selected=tk.StringVar(value='ALL'); self.filter=tk.StringVar(value='ALL')
        self.grid_columnconfigure(1,weight=1); self.grid_rowconfigure(0,weight=1)
        side=ctk.CTkFrame(self,width=205,fg_color='#111c30',corner_radius=0); side.grid(row=0,column=0,sticky='ns'); side.grid_propagate(False)
        ctk.CTkLabel(side,text='NETLAYER',font=('Segoe UI',25,'bold'),text_color='#38bdf8').pack(pady=(25,0))
        ctk.CTkLabel(side,text='APPLICATION LAYER STUDIO',font=('Segoe UI',10)).pack(pady=(0,25))
        for name in ['ALL']+[n for n,_ in run_all.DEMOS]+['HTTPS','FTPS','SSH','IMAP','IMAPS']:
            ctk.CTkButton(side,text='Overview / All demos' if name=='ALL' else name,anchor='w',fg_color='transparent',hover_color='#253a56',command=lambda n=name:self.choose(n)).pack(fill='x',padx=12,pady=3)
        ctk.CTkLabel(side,text='Local loopback laboratory\nTCP / UDP sockets',text_color='#94a3b8').pack(side='bottom',pady=20)
        body=ctk.CTkFrame(self,fg_color='transparent'); body.grid(row=0,column=1,sticky='nsew',padx=22,pady=18)
        self.heading=ctk.CTkLabel(body,text='Network overview',font=('Segoe UI',29,'bold')); self.heading.pack(anchor='w')
        self.description=ctk.CTkLabel(body,text='Real application-layer socket demonstrations',text_color='#94a3b8'); self.description.pack(anchor='w',pady=(0,12))
        cards=ctk.CTkFrame(body,fg_color='transparent'); cards.pack(fill='x',pady=8)
        self.metrics={}
        for i,(key,label) in enumerate([('servers','Servers started'),('events','Log events'),('tx','TX log lines'),('rx','RX log lines')]):
            cards.grid_columnconfigure(i,weight=1); f=ctk.CTkFrame(cards,fg_color='#17263d'); f.grid(row=0,column=i,sticky='ew',padx=4)
            ctk.CTkLabel(f,text=label,text_color='#a8b8cc').pack(pady=(10,0)); v=ctk.CTkLabel(f,text='0',font=('Segoe UI',28,'bold'),text_color='#38bdf8'); v.pack(pady=(0,10)); self.metrics[key]=v
        controls=ctk.CTkFrame(body,fg_color='transparent'); controls.pack(fill='x',pady=8)
        self.store=Store()
        self.buttons=[]
        for label,cmd in [('Start servers',self.start),('Run selected',self.run),('Stop servers',self.stop)]:
            b=ctk.CTkButton(controls,text=label,command=cmd,width=125); b.pack(side='left',padx=4); self.buttons.append(b)
        ctk.CTkButton(controls,text='Analytics',width=90,command=lambda:open_analytics(self)).pack(side='left',padx=4)
        ctk.CTkButton(controls,text='Network analysis',width=130,command=lambda:open_visualizer(self)).pack(side='left',padx=4)
        self.status=ctk.CTkLabel(controls,text='Idle',text_color='#94a3b8'); self.status.pack(side='right',padx=5)
        self.workspace=ctk.CTkFrame(body,fg_color="#17263d")
        self.tools=tools=ctk.CTkFrame(body,fg_color='transparent'); tools.pack(fill='x',pady=(12,5))
        ctk.CTkLabel(tools,text='LIVE APPLICATION EVENTS',font=('Segoe UI',14,'bold')).pack(side='left')
        ctk.CTkButton(tools,text='Export CSV',width=90,command=self.export).pack(side='right',padx=4)
        ctk.CTkButton(tools,text='Clear view',width=85,command=self.clear).pack(side='right',padx=4)
        ctk.CTkOptionMenu(tools,values=['ALL']+list(config.PORTS)+['HTTPS','FTPS','SSH','IMAP','IMAPS'],variable=self.filter,command=lambda _:self.redraw(),width=100).pack(side='right',padx=4)
        self.log=ctk.CTkTextbox(body,fg_color='#080f1c',font=('Consolas',12),wrap='none'); self.log.pack(fill='both',expand=True); self.log.configure(state='disabled')
        ctk.CTkLabel(body,text='TX/RX are endpoint log directions, not packet counts. Demo traffic stays on localhost.',text_color='#94a3b8',font=('Segoe UI',11)).pack(anchor='w',pady=5)
        self.protocol('WM_DELETE_WINDOW',self.close); self.after(150,self.poll)
    def choose(self,name):
        self.selected.set(name); self.heading.configure(text='Network overview' if name=='ALL' else name+' laboratory')
        key='FTP' if name=='FTPBAD' else name
        self.filter.set(key); self.redraw()
        self.build_workspace(name)
        self.description.configure(text='All local protocol demonstrations' if name=='ALL' else 'Run the existing '+name+' socket demonstration')
    def build_workspace(self,name):
        self.workspace.pack_forget()
        for child in self.workspace.winfo_children(): child.destroy()
        if name in ('SSH','IMAP','IMAPS'):
            self.build_extra_workspace(name); return
        if name in ('HTTPS','FTPS'):
            self.build_secure_workspace(name); return
        if name in ('TELNET','DHCP'):
            self.build_address_workspace(name); return
        if name in ('FTP','SMTP','POP3'):
            self.build_transfer_workspace(name); return
        if name not in ('HTTP','DNS'): return
        self.workspace.pack(fill='x',pady=5,before=self.tools)
        bar=ctk.CTkFrame(self.workspace,fg_color='transparent'); bar.pack(fill='x',padx=8,pady=6)
        kind=ctk.CTkOptionMenu(bar,values=['GET','POST','HEAD'] if name=='HTTP' else ['A','CNAME'],width=90); kind.pack(side='left',padx=4)
        target=ctk.CTkEntry(bar); target.pack(side='left',fill='x',expand=True,padx=4); target.insert(0,'/index.html' if name=='HTTP' else 'www.cnclab.local')
        body=ctk.CTkEntry(self.workspace,placeholder_text='POST form body (key=value)')
        if name=='HTTP': body.pack(fill='x',padx=12,pady=3)
        result=ctk.CTkTextbox(self.workspace,height=135,font=('Consolas',12)); result.pack(fill='x',padx=12,pady=(3,8))
        def send():
            if self.busy: return
            k,t,b=kind.get(),target.get(),body.get()
            def work():
                self.start_impl()
                value=ic.http_request(k,t,b) if name=='HTTP' else ic.dns_lookup(t,k)
                self.workspace_results.put((result,value))
            self.task(work)
        ctk.CTkButton(bar,text='Send request' if name=='HTTP' else 'Resolve',command=send,width=110).pack(side='left',padx=4)
    def build_transfer_workspace(self,name):
        self.workspace.pack(fill='x',pady=5,before=self.tools)
        bar=ctk.CTkFrame(self.workspace,fg_color='transparent'); bar.pack(fill='x',padx=8,pady=4)
        fields={}
        def entry(parent,key,value,secret=False):
            f=ctk.CTkFrame(parent,fg_color='transparent'); f.pack(side='left',fill='x',expand=True,padx=3)
            ctk.CTkLabel(f,text=key).pack(anchor='w')
            e=ctk.CTkEntry(f,show='*' if secret else ''); e.pack(fill='x'); e.insert(0,value); fields[key]=e
        if name=='SMTP':
            entry(bar,'Sender','user1@cnclab.local'); entry(bar,'Recipient','user2@cnclab.local')
            row=ctk.CTkFrame(self.workspace,fg_color='transparent'); row.pack(fill='x',padx=8)
            entry(row,'Subject','NetLayer test')
            body=ctk.CTkTextbox(self.workspace,height=65); body.pack(fill='x',padx=12,pady=4); body.insert('1.0','Hello from NetLayer Lab')
        else:
            entry(bar,'Username','student' if name=='FTP' else 'user2'); entry(bar,'Password','cnc2026' if name=='FTP' else '1234',True)
            row=ctk.CTkFrame(self.workspace,fg_color='transparent'); row.pack(fill='x',padx=8,pady=4)
            action=ctk.CTkOptionMenu(row,values=['List','Upload','Download'] if name=='FTP' else ['List','Retrieve']); action.pack(side='left',padx=3)
            if name=='FTP':
                mode=ctk.CTkOptionMenu(row,values=['Passive','Active']); mode.pack(side='left',padx=3); entry(row,'Remote filename','readme.txt')
            else: entry(row,'Message number','1')
        result=ctk.CTkTextbox(self.workspace,height=105,font=('Consolas',12)); result.pack(fill='x',padx=12,pady=4)
        def send():
            if self.busy: return
            v={k:e.get() for k,e in fields.items()}
            if name=='SMTP':
                text=body.get('1.0','end-1c'); fn=lambda:ic.smtp_send(v['Sender'],v['Recipient'],v['Subject'],text)
            elif name=='POP3':
                a=action.get(); fn=lambda:ic.pop3_operation(a,v['Username'],v['Password'],v['Message number'])
            else:
                a,m=action.get(),mode.get(); local=''; remote=v['Remote filename']
                if a=='Upload': local=filedialog.askopenfilename()
                elif a=='Download': local=filedialog.asksaveasfilename(initialfile=remote)
                if a!='List' and not local:return
                fn=lambda:ic.ftp_operation(a,v['Username'],v['Password'],m,remote,local)
            def work():
                self.start_impl(); self.workspace_results.put((result,fn()))
            self.task(work)
        ctk.CTkButton(self.workspace,text='Send email' if name=='SMTP' else 'Execute operation',command=send).pack(anchor='e',padx=12,pady=4)
    def build_address_workspace(self,name):
        self.workspace.pack(fill='x',pady=5,before=self.tools)
        row=ctk.CTkFrame(self.workspace,fg_color='transparent'); row.pack(fill='x',padx=8,pady=4)
        def entry(label,value,secret=False):
            f=ctk.CTkFrame(row,fg_color='transparent'); f.pack(side='left',fill='x',expand=True,padx=3)
            ctk.CTkLabel(f,text=label).pack(anchor='w')
            e=ctk.CTkEntry(f,show='*' if secret else ''); e.pack(fill='x'); e.insert(0,value); return e
        if name=='TELNET':
            a=entry('Username','admin'); b=entry('Password','cisco123',True)
            commands=ctk.CTkTextbox(self.workspace,height=65); commands.pack(fill='x',padx=12); commands.insert('1.0','show ip interface brief\nenable\nshow run')
        else:
            a=entry('MAC address','00:1a:2b:3c:4d:60'); b=entry('Hostname','PC2'); ip=entry('IP to release','192.168.50.100')
            action=ctk.CTkOptionMenu(self.workspace,values=['Obtain','Release']); action.pack(anchor='w',padx=12)
        result=ctk.CTkTextbox(self.workspace,height=115,font=('Consolas',12)); result.pack(fill='x',padx=12,pady=4)
        def execute():
            if self.busy:return
            av,bv=a.get(),b.get()
            if name=='TELNET':
                cmd=commands.get('1.0','end-1c'); fn=lambda:ic.telnet_commands(av,bv,cmd)
            else:
                op,addr=action.get(),ip.get(); fn=lambda:ic.dhcp_operation(op,av,bv,addr)
            def work():
                self.start_impl(); self.workspace_results.put((result,fn()))
            self.task(work)
        ctk.CTkButton(self.workspace,text='Run commands' if name=='TELNET' else 'Execute DHCP',command=execute).pack(anchor='e',padx=12,pady=4)
    def build_secure_workspace(self,name):
        self.workspace.pack(fill='x',pady=5,before=self.tools)
        row=ctk.CTkFrame(self.workspace); row.pack(fill='x',padx=8,pady=5)
        def entry(value,secret=False):
            e=ctk.CTkEntry(row,show='*' if secret else ''); e.pack(side='left',fill='x',expand=True,padx=3); e.insert(0,value); return e
        op=ctk.CTkOptionMenu(row,values=['GET','POST','HEAD'] if name=='HTTPS' else ['List','Upload','Download']); op.pack(side='left')
        if name=='HTTPS': a=entry('/index.html'); b=entry('hello TLS')
        else: a=entry('student'); b=entry('cnc2026',True); remote=entry('readme.txt')
        result=ctk.CTkTextbox(self.workspace,height=135); result.pack(fill='x',padx=8,pady=5)
        def execute():
            if self.busy:return
            action,av,bv=op.get(),a.get(),b.get(); path=''; filename=''
            if name=='FTPS':
                filename=remote.get()
                if action=='Upload':path=filedialog.askopenfilename()
                elif action=='Download':path=filedialog.asksaveasfilename(initialfile=filename)
                if action!='List' and not path:return
            def work():
                common.ensure_dirs()
                if self.secure is None:self.secure=SecureLab()
                value=self.secure.https(action,av,bv) if name=='HTTPS' else self.secure.ftps(action,av,bv,filename,path)
                self.workspace_results.put((result,value))
            self.task(work)
        ctk.CTkButton(self.workspace,text='Execute verified TLS operation',command=execute).pack(pady=5)
    def build_extra_workspace(self,name):
        self.workspace.pack(fill='x',pady=5,before=self.tools)
        row=ctk.CTkFrame(self.workspace); row.pack(fill='x',padx=8,pady=5)
        def entry(value,secret=False):
            e=ctk.CTkEntry(row,show='*' if secret else ''); e.pack(side='left',fill='x',expand=True,padx=3); e.insert(0,value); return e
        user=entry('admin' if name=='SSH' else 'user2'); pw=entry('cisco123' if name=='SSH' else '1234',True)
        op=ctk.CTkOptionMenu(row,values=['Command'] if name=='SSH' else ['List','Retrieve']); op.pack(side='left')
        arg=entry('show ip route' if name=='SSH' else '1')
        result=ctk.CTkTextbox(self.workspace,height=135); result.pack(fill='x',padx=8,pady=5)
        def execute():
            if self.busy:return
            u,p,o,a=user.get(),pw.get(),op.get(),arg.get()
            def work():
                common.ensure_dirs()
                if self.extra is None:self.extra=ExtraLab()
                self.workspace_results.put((result,self.extra.execute(name,u,p,o,a)))
            self.task(work)
        ctk.CTkButton(self.workspace,text='Execute laboratory operation',command=execute).pack(pady=5)
    def task(self,fn):
        if self.busy:return
        self.busy=True; self.status.configure(text='Working...')
        for b in self.buttons:b.configure(state='disabled')
        def work():
            try: fn(); self.results.put(('Ready',None))
            except Exception as e:self.results.put(('Error',str(e)))
        threading.Thread(target=work,daemon=True).start()
    def start_impl(self):
        if not self.servers:
            common.ensure_dirs(); self.servers=run_all.start_servers()
    def start(self):self.task(self.start_impl)
    def run(self):
        selected=self.selected.get()
        if selected in ("HTTPS","FTPS","SSH","IMAP","IMAPS"):
            messagebox.showinfo("TLS laboratory","Use Execute verified TLS operation in the workspace."); return
        def work():
            self.start_impl()
            for name,fn in run_all.DEMOS:
                if selected=='ALL' or name==selected:
                    common.log('FTP' if name=='FTPBAD' else name,'**','GUI demo started'); fn(); time.sleep(.2)
        self.task(work)
    def stop_impl(self):
        if self.extra is not None:self.extra.stop(); self.extra=None
        if self.secure is not None:self.secure.stop(); self.secure=None
        for s in reversed(self.servers):s.stop()
        self.servers=[]
    def stop(self):self.task(self.stop_impl)
    def append(self,events):
        lines=[]
        for e in events:
            if self.filter.get() in ('ALL',e['protocol']):
                lines.append(f"{e['timestamp']}  {e['protocol']:<7} {e['direction']:<3} {e['message']}\n")
        if lines:
            self.log.configure(state='normal'); self.log.insert('end',''.join(lines)); self.log.see('end'); self.log.configure(state='disabled')
    def redraw(self):
        self.log.configure(state='normal'); self.log.delete('1.0','end'); self.log.configure(state='disabled'); self.append(self.events)
    def clear(self):self.events.clear(); self.redraw()
    def poll(self):
        while not self.workspace_results.empty():
            widget,value=self.workspace_results.get_nowait()
            if widget.winfo_exists():
                widget.delete("1.0","end"); widget.insert("1.0",value)
        new=common.get_events(after_id=self.cursor)
        if new:
            self.store.add(new)
            self.cursor=new[-1]['id']; full=len(self.events)+len(new)>self.events.maxlen; self.events.extend(new)
            if full:self.redraw()
            else:self.append(new)
        counts=Counter(e['direction'] for e in self.events)
        for key,val in [('servers',len(self.servers)+(2 if self.secure else 0)+(3 if self.extra else 0)),('events',len(self.events)),('tx',counts['TX']),('rx',counts['RX'])]:self.metrics[key].configure(text=str(val))
        try:
            status,error=self.results.get_nowait(); self.busy=False; self.status.configure(text=status)
            for b in self.buttons:b.configure(state='normal')
            if error:messagebox.showerror('Operation failed',error)
        except queue.Empty:pass
        self.after(150,self.poll)
    def export(self):
        path=filedialog.asksaveasfilename(defaultextension='.csv',filetypes=[('CSV','*.csv')])
        if path:
            try:
                with open(path,'w',newline='',encoding='utf-8-sig') as f:
                    w=csv.DictWriter(f,fieldnames=['id','timestamp','protocol','direction','message','thread']); w.writeheader()
                    for e in self.events:w.writerow({k: ('\''+v if isinstance(v,str) and v.startswith(('=','+','-','@','\t','\r')) else v) for k,v in e.items()})
            except OSError as e:messagebox.showerror('Export failed',str(e))
    def close(self):
        if self.busy:messagebox.showinfo('Please wait','A network operation is still running.'); return
        self.stop_impl(); self.store.add(common.get_events(after_id=self.cursor)); self.store.close(); self.destroy()

if __name__=='__main__':
    App().mainloop()
