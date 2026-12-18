import sqlite3
from heartbeat.health import recent as signal_recent
import time
from contextlib import closing

class Stats:
    def __init__(self,path):
        self.path=path
        self.pending=[]
        self.prev={}
        self.last=0

    def connect(self):
        db=sqlite3.connect(self.path,timeout=3)
        db.execute('PRAGMA journal_mode=WAL')
        db.executescript("""
        CREATE TABLE IF NOT EXISTS eventos(t REAL,uid INTEGER,kind TEXT,cause TEXT,place INTEGER,server TEXT);
        CREATE INDEX IF NOT EXISTS event_date ON eventos(t);
        CREATE TABLE IF NOT EXISTS sessoes(uid INTEGER,start REAL,end REAL,cause TEXT);
        CREATE TABLE IF NOT EXISTS tempo(uid INTEGER,start REAL,end REAL,online INTEGER);
        CREATE INDEX IF NOT EXISTS time_date ON tempo(end);
        """)
        return db

    def clean(self,days):
        cutoff=time.time()-86400*days
        with closing(self.connect()) as db,db:
            db.execute('DELETE FROM eventos WHERE t<?',(cutoff,))
            db.execute('DELETE FROM tempo WHERE end<?',(cutoff,))
            db.execute('DELETE FROM sessoes WHERE end<?',(cutoff,))
            if not self.prev:db.execute("UPDATE sessoes SET end=COALESCE((SELECT MAX(end) FROM tempo WHERE tempo.uid=sessoes.uid),start),cause='interrompida' WHERE end IS NULL")

    def observe(self,rows,now):
        current={}
        for r in rows:
            if not r.get('rejoin'):continue
            uid=r['userId']
            online=signal_recent(r) and not r.get('errorCode')
            attempts=r.get('attempts',0)
            old=self.prev.get(uid)
            prior=old[1] if old else False
            cause=r.get('cause','desconhecida')
            def event(kind):
                self.pending.append(('INSERT INTO eventos VALUES(?,?,?,?,?,?)',
                    (now,uid,kind,cause,r.get('place'),str(r.get('jobId',''))[:64])))
            if old and 0<now-old[0]<=15:
                self.pending.append(('INSERT INTO tempo VALUES(?,?,?,?)',(uid,old[0],now,prior)))
            if old and attempts>old[2]:
                if old[2] and not prior:event('falha')
                event('tentativa')
            if online and not prior:
                event('conexão')
                if old and old[2]:event('sucesso')
                self.pending.append(('INSERT INTO sessoes VALUES(?,?,NULL,NULL)',(uid,now)))
            if prior and not online:
                event('queda')
                self.pending.append(('UPDATE sessoes SET end=?,cause=? WHERE uid=? AND end IS NULL',(now,cause,uid)))
            current[uid]=(now,online,attempts)
        for uid in self.prev.keys()-current.keys():
            start,online,_=self.prev[uid]
            end=now if 0<now-start<=15 else start
            if end>start:
                self.pending.append(('INSERT INTO tempo VALUES(?,?,?,?)',(uid,start,end,online)))
            self.pending.append(("UPDATE sessoes SET end=?,cause='pausa' WHERE uid=? AND end IS NULL",(end,uid)))
        self.prev=current
        if now-self.last>=5:self.flush()

    def flush(self):
        if self.pending:
            with closing(self.connect()) as db,db:
                for sql,args in self.pending:db.execute(sql,args)
            self.pending.clear()
        self.last=time.time()

    def query(self,start,end,ids=None):
        self.flush()
        out={}
        def entry(uid):
            return out.setdefault(uid,dict(id=uid,online=0,monitorado=0,tentativas=0,reconexoes=0,quedas=0,causas={}))
        with closing(self.connect()) as db:
            for uid,total,on in db.execute("""SELECT uid,sum(min(end,?)-max(start,?)),sum((min(end,?)-max(start,?))*online)
                FROM tempo WHERE end>? AND start<? GROUP BY uid""",(end,start,end,start,start,end)):
                entry(uid).update(online=round(on),monitorado=round(total))
            for uid,kind,cause,n in db.execute('SELECT uid,kind,cause,count(*) FROM eventos WHERE t>=? AND t<? GROUP BY uid,kind,cause',(start,end)):
                r=entry(uid)
                if kind=='queda':
                    r['quedas']+=n
                    r['causas'][cause]=n
                if kind=='tentativa':r['tentativas']+=n
                if kind=='sucesso':r['reconexoes']+=n
        for r in out.values():
            r['disponibilidade']=round(100*r['online']/r['monitorado'],2) if r['monitorado'] else None
        return [r for uid,r in out.items() if ids is None or uid in ids]
