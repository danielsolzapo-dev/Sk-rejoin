"""Local organization, problem detection and account filters."""
from collections import Counter
from datetime import datetime
from pathlib import Path
import re
import shlex
import time
from .storage import load
from ui_refinement import semantic_state

SUGGESTIONS=('status:erro','status:conectada','status:desconectada','status:aguardando',
             'favorita:sim','favorita:não','online>2h','sem:apelido','sem:grupo','sem:destino','ping>100')
STATES={'online':'conectada','offline':'desconectada','loading':'aguardando','error':'erro','block':'conflito'}


def settings(root):
    raw=load(Path(root)/'account-tools.json')
    result=dict(attention=True,advanced=True,periodic=False,startup=False,clock='09:00',spacing=15,
                views={},ignored={},sessions={},seen={},references={},day='')
    for k,v in result.items():
        if type(raw.get(k)) is type(v):result[k]=raw[k]
    result['spacing']=max(5,min(3600,result['spacing']))
    result['views']={k:v for k,v in result['views'].items() if isinstance(v,str)}
    for name in ('ignored','seen'):
        result[name]={k:v for k,v in result[name].items() if type(v) in (int,float)}
    result['sessions']={k:v for k,v in result['sessions'].items() if isinstance(v,dict)}
    result['references']={k:v for k,v in result['references'].items() if isinstance(v,str) and re.fullmatch('R[0-9a-f]{32}',v)}
    return result


def place(row):
    return (row.get('profile') or {}).get('place') or row.get('place')


def state(row):
    if row.get('status')=='Desconectada':return 'desconectada'
    return STATES.get(semantic_state(row),'desconectada')


def parse(query):
    try:parts=shlex.split(query)
    except ValueError:parts=query.split()
    filters=[]
    words=[]
    for word in parts:
        if re.fullmatch(r'(?i)(?:status|grupo|favorita|sem):.+|online>\d+[smhd]?|ping>\d+',word):
            filters.append(word.casefold())
        else:words.append(word)
    return (' '.join(words) if filters else query).strip().casefold(),filters


def matches(filters,key,row,data,favorites):
    for term in filters:
        kind,_,value=term.partition(':')
        if kind=='status':
            if state(row)!=value:return False
        elif kind=='grupo':
            group=data['groups'].get(data['members'].get(key),{})
            if group.get('name','').casefold()!=value:return False
        elif kind=='favorita':
            if value not in ('sim','nao','não') or (key in favorites)!=(value=='sim'):return False
        elif kind=='sem':
            fields={'apelido':data['notes'].get(key,{}).get('alias'),'grupo':data['members'].get(key),'destino':place(row)}
            if value not in fields or fields[value]:return False
        else:
            field,number=term.split('>')
            factor={'s':1,'m':60,'h':3600,'d':86400}.get(number[-1],1)
            value=row.get('ping') if field=='ping' else row.get('connected')
            if not isinstance(value,(int,float)) or len(number)>12 or value<=int(number.rstrip('smhd'))*factor:return False
    return True


def reason(row,invalid,session):
    if isinstance(session,dict) and session.get('saved')==row.get('saved') and session.get('invalid'):
        return 'Sessão inválida','Reautenticar'
    if row.get('userId') in invalid:return 'Pareamento do Heartbeat inválido','Ver detalhes'
    if row.get('status')=='Desconectada':return None
    if (row.get('block') or {}).get('conflictUserId') or (row.get('heartbeat') or {}).get('conflict'):
        return 'Conflito de servidor','Ver detalhes'
    if row.get('connected') is not None and not row.get('errorCode'):return None
    attempts=row.get('attempts') or 0
    if attempts>=2 and (row.get('errorCode') or state(row)=='erro' or attempts>=(row.get('maxAttempts') or 99)):
        return 'Falhas repetidas','Reconectar'
    if (row.get('age') or 0)>=120 and (row.get('rejoin') or row.get('processOpen')):
        return 'Sem sinal há 2 min ou mais','Ver detalhes' if row.get('processOpen') else 'Reconectar'
    return None


def audit(rows,data,seen,now):
    names=Counter(r['username'].casefold() for r in rows.values())
    for key,row in rows.items():
        findings=[]
        if names[row['username'].casefold()]>1:findings.append('Nome duplicado')
        profile=row.get('profile') or {}
        if not profile.get('place'):findings.append('Sem Place ID salvo')
        if not data['notes'].get(key,{}).get('alias'):findings.append('Sem apelido')
        if not data['members'].get(key):findings.append('Sem grupo')
        if not all(profile.get(k) for k in ('place','delay','max_attempts')):findings.append('Perfil incompleto')
        first=seen.get(key)
        if isinstance(first,(int,float)) and 0<first<=now-30*86400:
            findings.append('Sem conexão observada há 30 dias')
        if findings:yield key,findings


def update_destination(app,key,expected,target):
    """Change just the saved destination, with a guarded inverse for inactive accounts."""
    uid=int(key)
    if target is not None and (type(target)!=int or not 0<target<10**16):raise ValueError()
    with app.LOCK:
        if app.BUSY or uid in app.REJOIN:raise ValueError()
        if not any(r['userId']==uid for r in app.accounts.accounts()):raise ValueError()
        profiles=app.accounts.read(app.PROFILES,{})
        profile=profiles.get(key,{})
        if profile.get('place')!=expected:raise ValueError()
        if target is None:
            profile.pop('place',None)
            if not profile:profiles.pop(key,None)
        else:profiles.setdefault(key,{})['place']=target
        app.accounts.write(app.PROFILES,profiles)
        if app.HB:app.HB.profiles=profiles


class Checks:
    """One linked account at a time. No credentials in the UI or work results."""
    def __init__(self,h,config,save,refresh):
        self.h,self.cfg,self.save,self.refresh=h,config,save,refresh
        self.queue=[]
        self.start=True
        self.running=False
        self.next=0
        self.unknown=0

    def schedule(self,rows,now=None):
        if not rows or self.running or self.queue or self.h.locked:return
        now=now or datetime.now()
        day=now.date().isoformat()
        due=self.cfg['periodic'] and self.cfg['day']!=day and now.strftime('%H:%M')>=self.cfg['clock']
        startup=self.start and self.cfg['startup']
        self.start=False
        if startup or due:
            if due:self.cfg['day']=day
            self.begin(rows)

    def begin(self,rows):
        if self.running or self.queue or not rows:return
        self.unknown=0
        self.queue=[(k,r.get('saved')) for k,r in rows.items()]
        self.step()

    def step(self):
        h=self.h
        if h.engine.closed:return
        if not self.queue:
            self.save()
            h.notice(f'Verificação concluída · {self.unknown} sem confirmação.')
            return
        if h.locked or time.monotonic()<self.next:
            h.root.after(1000,self.step)
            return
        key,saved=self.queue.pop(0)
        row=h.ui.rows.get(key)
        if not row or row.get('saved')!=saved:
            h.root.after_idle(self.step)
            return
        self.running=True
        def done(verdict):
            self.running=False
            current=h.ui.rows.get(key)
            if current and current.get('saved')==saved and verdict in ('valid','invalid'):
                self.cfg['sessions'][key]=dict(saved=saved,invalid=verdict=='invalid')
            else:self.unknown+=1
            self.refresh()
            self.next=time.monotonic()+self.cfg['spacing']
            if verdict=='limited':
                self.next=max(self.next,time.monotonic()+300)
                self.unknown+=len(self.queue)
                self.queue.clear()
            h.root.after_idle(self.step)
        h.work(lambda:h.engine.app.accounts.linked_status(int(key),row['username'],saved),
               done,h.engine.net,lambda _:done('unknown'))
