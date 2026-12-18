import base64
import json
import secrets
import threading
import time
from collections import Counter,deque
from concurrent.futures import ThreadPoolExecutor
from features.storage import load,write
from .health import settings,Signal,WAIT,LOST,PAUSE,idle,IDLE

def parse(handler):
    length=int(handler.headers.get('Content-Length','0'))
    if not 0<length<=4096 or handler.headers.get('Transfer-Encoding'):raise ValueError()
    if handler.headers.get_content_type() not in ('application/json','application/x-www-form-urlencoded','text/plain'):
        raise ValueError()
    v=json.loads(handler.rfile.read(length).decode('utf8'))
    if not isinstance(v,dict):raise ValueError()
    return v

def validate(v,pattern):
    for key in ('userId','placeId'):
        if type(v.get(key))!=int or not 0<v[key]<2**63:raise ValueError()
    session=v.get('session')
    if not isinstance(session,str) or not 1<=len(session)<=80:raise ValueError()
    for key in ('jobId','failedJobId'):
        job=v.get(key,'')
        if not isinstance(job,str) or (job and not pattern.fullmatch(job)):raise ValueError()
    for k in ('readyForBlock','fpsSupported'):
        if k in v and type(v[k])!=bool:raise ValueError()
    for k,limit in [('seq',2**63),('version',65536),('errorCode',100000)]:
        if v.get(k) is not None and (type(v[k])!=int or not 0<=v[k]<limit):raise ValueError()
    for k,lo,hi in [('interval',1,120),('sentAt',0,10**15),('retryIn',0,86400)]:
        if k in v and (type(v[k]) not in (int,float) or not lo<=v[k]<=hi):raise ValueError()
    if 'status' in v and (not isinstance(v['status'],(str,dict)) or len(json.dumps(v['status']))>1024):
        raise ValueError()

class Monitor:
    def __init__(self,app):
        self.a=app
        root=app.accounts.ROOT
        self.path=root/'heartbeat-settings.json'
        self.history=root/'heartbeat-state.json'
        self.keys=root/'heartbeat-pairing.json'
        self.c=settings(load(self.path))
        self.seen=load(self.history).get('seen',{})
        if not isinstance(self.seen,dict):self.seen={}
        self.encrypted=load(self.keys).get('tokens',{})
        if not isinstance(self.encrypted,dict):self.encrypted={}
        self.tokens={}
        for key,blob in self.encrypted.items():
            if not key.isdecimal() or len(key)>19:continue
            try:self.tokens[int(key)]=app.accounts.protect(base64.b64decode(blob),True)
            except Exception:self.tokens[int(key)]=None
        self.signals={}
        self.last_log={}
        self.rejects=Counter()
        self.invalid=set()
        self.rate={}
        self.offline=False
        self.paused=set()
        self.pending=set()
        self.moves={}
        self.tasks=ThreadPoolExecutor(2,thread_name_prefix='HB')
        self.events=deque(maxlen=512)
        self.io_lock=threading.Lock()
        self.known=set()
        self.profiles={}
        self.block=False
        self.reload()
        self.last_flush=self.last_tick=time.monotonic()
        self.wall=time.time()
        self.safe=0
        self.saving=False
        self.dirty=False
        self.probe=None
        self.service=None

    def reload(self):
        a=self.a
        known={r['userId'] for r in a.accounts.accounts()}
        profiles=a.accounts.read(a.PROFILES,{})
        block=a.block_enabled()
        with a.LOCK:
            self.known=known
            self.profiles=profiles
            self.block=block
            for uid in list(self.signals):
                if uid not in known:self.forget(uid)
            for uid in known:
                if uid not in self.signals:self.signals[uid]=Signal(time.monotonic())

    def forget(self,uid):
        self.known.discard(uid)
        self.paused.discard(uid)
        self.invalid.discard(uid)
        for store in (self.signals,self.moves,self.rate,self.rejects):store.pop(uid,None)
        self.seen.pop(str(uid),None)
        self.dirty=True

    def pair(self,uid,action):
        with self.io_lock:return self._pair(uid,action)

    def _pair(self,uid,action):
        if uid not in self.known:raise ValueError('Selecione uma conta.')
        if action=='show':return (self.tokens.get(uid) or b'').decode()
        if action not in ('disable','generate'):raise ValueError()
        token=secrets.token_urlsafe(32).encode() if action=='generate' else None
        encrypted=self.encrypted.copy()
        if token:encrypted[str(uid)]=base64.b64encode(self.a.accounts.protect(token)).decode()
        else:encrypted.pop(str(uid),None)
        write(self.keys,{'tokens':encrypted})
        with self.a.LOCK:
            self.encrypted=encrypted
            if token:self.tokens[uid]=token
            else:self.tokens.pop(uid,None)
            self.invalid.discard(uid)
            if uid in self.known:self.signals[uid]=Signal(time.monotonic())
        self.event(uid,'Pareamento atualizado')
        return ''

    def event(self,uid,text):
        self.events.append((uid,text,time.time()))

    def reject(self,uid=None,kind='inválido',code=400):
        with self.a.LOCK:
            k=uid if uid in self.known else kind
            self.rejects[k]+=1
            now=time.monotonic()
            if now-self.last_log.get(kind,-100)>30:
                self.event(None,'Sinal rejeitado · '+kind)
                self.last_log[kind]=now
        return code,{'error':'Sinal rejeitado · '+kind}

    def grace(self,message):
        with self.a.LOCK:
            self.safe=time.monotonic()+self.c['wake']
            for s in self.signals.values():
                s.safe=self.safe
                s.confirm_at=None
            self.event(None,message+' · carência ativada')

    def accept(self,v,token=''):
        a=self.a
        try:validate(v,a.server_picker.JOB)
        except (ValueError,TypeError,RecursionError):return self.reject(v.get('userId') if type(v.get('userId'))==int else None)
        uid=v['userId']
        task=None
        with a.LOCK:
            now=time.monotonic()
            if uid not in self.known:return self.reject(None,'desconhecido',404)
            if uid in self.paused and self.c['new']:return 200,{'ok':True}
            q=self.rate.setdefault(uid,deque(maxlen=5))
            if len(q)==5 and now-q[0]<1:return self.reject(uid,'taxa excedida',429)
            q.append(now)
            if uid in self.tokens:
                if not self.tokens[uid] or not secrets.compare_digest(token.encode(),self.tokens[uid]):
                    self.invalid.add(uid)
                    return self.reject(uid,'pareamento inválido',401)
                self.invalid.discard(uid)
            s=self.signals[uid]
            before=s.state
            old=a.LIVE.get(uid)
            if not s.receive(now,v,self.c):return self.reject(uid,'duplicado ou antigo',409)
            if before!=s.state:self.event(uid,'Heartbeat · '+s.state)
            if old and (old['place'],old['jobId'])!=(v['placeId'],v.get('jobId','')):
                if not s.conflict or now-self.last_log.get(('conflict',uid),-100)>60:
                    self.event(uid,'Servidores conflitantes' if s.conflict else 'Troca de servidor')
                    self.last_log['conflict',uid]=now
                self.moves.pop(uid,None)
            continuous=old and old['session']==v['session'] and now-old['received']<20
            same_job=old and old['session']==v['session'] and old.get('jobId')==v.get('jobId','')
            since=old['since'] if continuous else now
            job=v.get('jobId','')
            error=v.get('errorCode') if v.get('errorCode') in a.HEARTBEAT_ERROR_CODES else None
            beat=dict(received=now,place=v['placeId'],session=v['session'],since=since,jobId=job,
                      readyForBlock=v.get('readyForBlock') is True,failedJobId=v.get('failedJobId',''),
                      errorCode=error,fpsSupported=v.get('fpsSupported') is True,retryIn=min(60,v.get('retryIn',0)),
                      joined=old.get('joined',now) if same_job else now)
            a.LIVE[uid]=beat
            if (not old or now-old['received']>=20) and before==s.state:self.event(uid,'Heartbeat recebido')
            if error!=(old or {}).get('errorCode'):
                self.event(uid,f'Erro de conexão {error}' if error else 'Heartbeat restaurado após erro de conexão')
            policy=a.REJOIN.get(uid)
            if policy and now-since>=120 and policy['attempts'] and not error:
                policy.update(attempts=0,next=0)
                self.tasks.submit(self.save_profiles)
            self.seen[str(uid)]={'time':time.time(),'state':s.state}
            self.dirty=True
            profile_fps=self.profiles.get(str(uid),{}).get('fps')
            reply=dict(ok=True,fps=a.GLOBAL_FPS.ceiling(profile_fps))
            if self.block and job and beat['readyForBlock'] and not beat['retryIn']:
                move=self.moves.pop(uid,None)
                if move and move[0]==(v['session'],job,v['placeId']) and now-move[1]<15:
                    reply.update(move[2])
                elif uid not in self.pending:
                    self.pending.add(uid)
                    task=self.tasks.submit(self.collision,uid,beat)
        # Preserve same-response BLOCK ACC when lookup is quick. Never wait for a slow lookup.
        if task:
            try:task.result(timeout=.15)
            except (TimeoutError,OSError,ValueError,KeyError):pass
            with a.LOCK:
                if self.block and a.LIVE.get(uid) is beat and uid in self.moves:
                    reply.update(self.moves.pop(uid)[2])
        return 200,reply

    def collision(self,uid,beat):
        try:
            result=self.a.collision_action(uid)
            if result:
                with self.a.LOCK:
                    if not self.block or uid not in self.known:return
                    self.moves[uid]=((beat['session'],beat['jobId'],beat['place']),time.monotonic(),result)
        finally:
            with self.a.LOCK:self.pending.discard(uid)

    def save_profiles(self):
        with self.a.LOCK:self.a.save_profiles()

    def activity(self,batch):
        # One history update for all accounts instead of one vault scan per signal.
        a=self.a
        with a.LOCK:
            history=a.accounts.read(a.HISTORY,[])
            if not isinstance(history,list):return
            names={row['userId']:row.get('username','') for row in a.accounts.accounts()}
            for uid,text,stamp in batch:
                beat=a.LIVE.get(uid,{})
                history.append(dict(time=time.strftime('%Y-%m-%d %H:%M:%S',time.localtime(stamp)),
                    unix=stamp,account=str(uid or 'Heartbeat'),accountName=names.get(uid,'Heartbeat'),
                    userId=uid,event=text,category='heartbeat',jobId=beat.get('jobId',''),
                    placeId=beat.get('place'),heartbeatAge=round(time.monotonic()-beat['received']) if beat else None))
            a.accounts.write(a.HISTORY,history[-500:])

    def flush(self):
        try:
            batch=[self.events.popleft() for _ in range(len(self.events))]
            if batch:self.activity(batch)
            with self.a.LOCK:
                if not self.dirty:return
                data=self.seen.copy()
                self.dirty=False
            write(self.history,{'seen':data})
        except Exception:
            self.dirty=True
        finally:self.saving=False

    def tick(self,offline=False):
        now=time.monotonic()
        wall=time.time()
        if now-self.last_tick>15 or abs((wall-self.wall)-(now-self.last_tick))>15:
            self.grace('Retomada ou alteração do relógio detectada')
        self.last_tick,self.wall=now,wall
        self.offline=offline
        for uid,s in self.signals.items():
            if idle(uid,self.a):
                s.start=now
                continue
            old=s.state
            state=s.evaluate(now,self.c,self.c['new'] and (uid in self.paused or offline))
            if state!=old:
                self.event(uid,'Heartbeat · '+state)
                if str(uid) in self.seen:
                    self.seen[str(uid)]={**self.seen[str(uid)],'state':state}
                    self.dirty=True
            if s.conflict and now-s.servers[-1][0]>=60:s.conflict=False
        if not self.saving and now-self.last_flush>=5:
            self.last_flush=now
            self.saving=True
            self.tasks.submit(self.flush)

    def snapshot(self):
        with self.a.LOCK:
            now=time.monotonic()
            rows={}
            for uid,s in self.signals.items():
                rows[str(uid)]=dict(s.summary(now),timeline=list(s.timeline),rejected=self.rejects[uid],
                    paired=uid in self.tokens,invalid=uid in self.invalid,seen=self.seen.get(str(uid),{}),
                    servers=[list(dest) for _,dest in s.servers])
                if idle(uid,self.a):rows[str(uid)]['state']=IDLE
            return dict(rows=rows,rejected=sum(self.rejects.values()),unknown=self.rejects['desconhecido'],
                        running=bool(self.service and self.service.running),port=self.a.PORT,config=self.c.copy())

    def close(self):
        self.tasks.shutdown(wait=True)
        self.flush()

    def pause(self,uid,paused):
        if paused:
            self.paused.add(uid)
            if self.c['new'] and uid in self.signals:self.signals[uid].evaluate(time.monotonic(),self.c,True)
        else:
            if uid in self.paused:self.signals[uid]=Signal(time.monotonic())
            self.paused.discard(uid)

    def configure(self,raw):
        with self.io_lock:self._configure(raw)

    def _configure(self,raw):
        c=settings({**self.c,**raw})
        write(self.path,c)
        with self.a.LOCK:
            if c['new']!=self.c['new']:self.grace('Modo do Heartbeat alterado')
            self.c=c

    def test(self):
        import urllib.request as http
        self.probe=secrets.token_urlsafe(16)
        try:
            body=json.dumps(dict(probe=self.probe,userId=1,placeId=1,session='test')).encode()
            req=http.Request(f'http://127.0.0.1:{self.a.PORT}/heartbeat',data=body,
                headers={'Content-Type':'application/json','X-Heartbeat-Key':self.a.KEY})
            with http.build_opener(http.ProxyHandler({})).open(req,timeout=3) as response:
                if not json.load(response).get('probe'):raise ValueError()
            return 'Serviço respondeu corretamente'
        finally:self.probe=None
