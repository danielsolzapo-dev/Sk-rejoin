"""Adapters for the existing watcher. Never increase per-profile attempt limits."""
import os
import sqlite3
import threading
import time
import random
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from . import internet,causes,recovery,logs,stats,outage,resources,daily
from .storage import Store,load,write
from .privacy import safe

class Engine:
    def __init__(self,root,app):
        self.app=app
        self.root=root
        self.personal=load(root/'personal-v1.json')
        from .presets import Modes
        self.modes=Modes(root,app)
        from .account_tools import settings
        self.account_options=settings(root)
        self.store=Store(root)
        from .connection import Connection
        self.connection=Connection(self)
        self.on=self.store.on
        self.opts=self.store.options
        self.link=internet.Link()
        self.outage=outage.Outage()
        self.stats=stats.Stats(root/'stats.db')
        self.resources=resources.Sampler()
        self.snap=root/'state_snapshot.json'
        self.pending=recovery.pending(self.snap) if self.on('recovery') else None
        self.signals={}
        self.delayed={}
        self.queue=[]
        self.rows=[]
        self.lastsnapshot=0
        self.lastrows=None
        self.logger=None
        self.closed=False
        self.io=ThreadPoolExecutor(1,thread_name_prefix='SK-data')
        self.net=ThreadPoolExecutor(2,thread_name_prefix='SK-network')
        self.sender=ThreadPoolExecutor(1,thread_name_prefix='SK-notify')
        self.alert=None
        self.report_lock=threading.Lock()
        self.recheck=False
        self.last_wall=time.time()
        self.logtime=0
        self.notices=load(root/'notices.json').get('items',[])
        if not isinstance(self.notices,list):self.notices=[]
        self.notices=[i for i in self.notices if isinstance(i,dict) and {'time','uid','kind','title','text','count','read'}<=i.keys()][:200]
        self.configure()

    def configure(self):
        if self.on('stats'):
            try:
                with self.report_lock:self.stats.clean(self.opts.get('retention',90))
            except (OSError, sqlite3.Error):
                self.store.set('stats',False)
                self.note(None,'Estatísticas indisponíveis. Verifique stats.db.')
        if self.on('logs'):self.logger=logs.configure(self.root/'logs',self.opts)
        if not self.on('stats') and self.stats.prev:
            with self.report_lock:
                self.stats.observe([],time.time())
                self.stats.flush()
        if not self.on('internet'):self.link=internet.Link()
        if not self.on('causes'):self.delayed.clear()

    def note(self,uid,text):
        if self.closed:return
        def worker():
            self.app.record(str(uid or 'Sistema'),safe(text))
        self.io.submit(worker)

    def signal(self,kind,title,uid=None):
        self.note(uid,title)
        if self.alert:self.alert(kind,title,uid)

    def poll(self,profiles):
        if not self.on('internet'):return False
        now=time.monotonic()
        if time.time()-self.last_wall>20:
            self.link.next=0
            self.link.checking=True
        self.last_wall=time.time()
        if now>=self.link.next:
            self.link.next=now+15
            def probe():
                ok=internet.check()
                with self.app.LOCK:
                    if not self.on('internet'):return
                    msg=self.link.result(ok,time.monotonic(),profiles)
                    if msg:self.signal('Internet',msg)
            self.net.submit(probe)
        return self.link.blocked()

    def decision(self,uid,policy,beat,binding,now):
        if not self.on('causes'):return None
        closed=bool(binding and not self.app.windows.same_process(*binding))
        old=self.delayed.get(uid)
        age=now-beat['received'] if beat else None
        row=dict(age=age,processClosed=closed,status=self.app.STATUS.get(uid,''),
                 errorCode=beat.get('errorCode') if beat and age<20 else None,
                 logSignal=self.signals.get(uid,'') if closed else '')
        cause,confidence=causes.classify(row)
        if confidence<.75:cause='desconhecida'
        if cause=='processo fechado' and beat and age<20 and not row['errorCode']:
            return None
        delay=causes.strategy(cause,policy['attempts'],policy['max_attempts'])
        if delay==-1:
            self.delayed.pop(uid,None)
            return None
        marker=(cause,policy['attempts'],id(policy))
        if not old or old[0]!=marker:
            self.delayed[uid]=(marker,now+(delay or 0))
            message='Reautenticar' if cause=='sessão expirada' else 'Limite atingido' if delay is None else f'aguardar {int(delay)} s'
            self.signal('Reautenticar' if cause=='sessão expirada' else 'Informação',f'{cause} · {message}',uid)
        if delay is None:
            self.app.STATUS[uid]='Reautenticar' if cause=='sessão expirada' else 'Limite de tentativas atingido'
            return False
        return now>=self.delayed[uid][1] and now>=policy.get('resume_after',0)

    def observe(self,rows):
        now=time.time()
        if self.on('causes') and now-self.logtime>15:
            self.logtime=now
            folder=Path(os.environ.get('LOCALAPPDATA',''))/'Roblox'/'logs'
            self.signals={uid:causes.signal(folder,b[0]) for uid,b in list(self.app.BINDINGS.items())}
        if self.on('stats'):
            with self.report_lock:self.stats.observe(rows,now)
        if self.on('outage'):
            msg=self.outage.observe(rows,self.link.offline,self.opts)
            if msg:
                self.signal('Queda em massa',msg)
                if self.outage.active:
                    with self.app.LOCK:
                        when=time.monotonic()
                        for uid in self.outage.down:
                            pol=self.app.REJOIN.get(uid)
                            if pol:
                                when+=random.uniform(3,10)
                                pol['resume_after']=when
                                pol['next']=max(pol['next'],when)
        if self.on('recovery') and not self.pending:
            marker=([(r['userId'],r.get('rejoin'),r.get('connected') is not None) for r in rows],self.queue[:])
            if marker!=self.lastrows or now-self.lastsnapshot>=30:
                recovery.snapshot(self.snap,rows,self.queue)
                self.lastsnapshot=now
                self.lastrows=marker

    def report(self,start,end,ids=None):
        with self.report_lock:return self.stats.query(start,end,ids)

    def summary(self,period):
        return daily.summary(self.report(*daily.period(period)),self.opts.get('hideDiscord',True))

    def close(self):
        self.closed=True
        self.net.shutdown(wait=False,cancel_futures=True)
        self.sender.shutdown(wait=False,cancel_futures=True)
        self.io.shutdown(wait=True)
        if self.on('recovery') and not self.pending:recovery.snapshot(self.snap,self.rows,self.queue,True)
        if self.on('stats'):
            with self.report_lock:
                self.stats.observe([],time.time())
                self.stats.flush()
