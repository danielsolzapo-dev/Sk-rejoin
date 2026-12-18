from collections import deque
from statistics import median, fmean, pstdev

WAIT, OK, BAD, LATE, LOST, PAUSE = ('Aguardando primeiro sinal','Saudável','Instável','Atrasado','Sem sinal','Pausado')
IDLE='Desconectada'

def idle(uid,app):
    status=app.STATUS.get(uid,'Pronta')
    return (uid not in app.LIVE and uid not in app.BINDINGS
            and (status in ('Pronta','Fechada pelo painel') or status.startswith('Monitoramento restaurado')))

COLORS = {IDLE:'muted',WAIT:'accent',OK:'success',BAD:'warning',LATE:'warning',LOST:'error',PAUSE:'muted'}
DEFAULT = dict(new=False, adaptive=False, confirm=True, interval=5, factor=3, margin=5,
               minimum=10, grace=120, wake=60, second=10, port=49327)
LIMITS = dict(interval=(1,120),factor=(2,10),margin=(0,60),minimum=(5,600),
              grace=(10,600),wake=(10,600),second=(2,120),port=(1024,65535))

def settings(raw):
    result = DEFAULT.copy()
    for k,v in raw.items():
        if k in LIMITS:
            lo,hi = LIMITS[k]
            if type(v) is int and lo<=v<=hi: result[k]=v
        elif k in result and type(v) is bool:
            result[k]=v
    return result

def recent(row):
    health=row.get('heartbeat')
    if health:return health['state'] in (OK,BAD,LATE)
    return row.get('age') is not None and row['age']<20

class Signal:
    def __init__(self,now):
        self.start=now
        self.last=self.seq=self.session=self.expected=None
        self.sequence_known=False
        self.state=WAIT
        self.total=self.delays=self.drops=self.streak=self.good=0
        self.lost=self.recovery=self.confirm_at=None
        self.gaps=deque(maxlen=60)
        self.losses=deque(maxlen=60)
        self.timeline=deque(maxlen=60)
        self.servers=deque(maxlen=10)
        self.retired=deque(maxlen=16)
        self.conflict=False
        self.pause=None
        self.safe=now

    def interval(self,c):
        if self.expected is not None:return self.expected
        if c['adaptive'] and len(self.gaps)>=3:
            return max(1,min(120,median(list(self.gaps)[-20:])))
        return c['interval']

    def loss(self):
        if not self.losses:return None
        n=sum(self.losses)
        return round(100*n/(len(self.losses)+n),1)

    def receive(self,now,v,c):
        session=v['session']
        seq=v.get('seq')
        if session!=self.session:
            if seq is not None and session in self.retired:return False
            if self.session is not None:self.retired.append(self.session)
            self.session=session
            self.seq=None
            self.losses.clear()
            self.gaps.clear()
            self.streak=0
            self.expected=None
            self.good=0
            self.last=None
        if seq is not None and self.seq is not None:
            if seq<=self.seq:return False
            if self.sequence_known:self.losses.append(seq-self.seq-1)
        else:self.losses.clear()
        self.sequence_known=seq is not None
        if seq is not None:self.seq=seq
        late=False
        if self.last is not None and self.last>=self.safe:
            gap=now-self.last
            late=gap>self.interval(c)+c['margin']
            if self.state!=LOST:self.gaps.append(gap)
        self.streak=self.streak+1 if late else 0
        self.delays+=int(late)
        self.good=1 if late else self.good+1
        self.total+=1
        self.expected=v.get('interval')
        self.last=now
        self.confirm_at=None
        self.timeline.append('late' if late else 'ok')
        dest=(v['placeId'],v.get('jobId',''))
        if not self.servers or dest!=self.servers[-1][1]:
            self.servers.append((now,dest))
            self.conflict=len(self.servers)>=3 and self.servers[-3][1]==dest and now-self.servers[-3][0]<60
        if self.pause is None:self.evaluate(now,c)
        return True

    def evaluate(self,now,c,paused=False):
        if paused:
            if self.pause is None:self.pause=now
            self.state=PAUSE
            return PAUSE
        if self.pause is not None:
            delta=now-self.pause
            self.start+=delta
            if self.last is not None:self.last=min(now,self.last+delta)
            self.pause=None
            self.safe=now+c['wake']
            self.confirm_at=None
        interval=self.interval(c)
        timeout=max(c['minimum'],interval*c['factor']+c['margin'])
        if now<self.safe and (self.last is None or self.last<self.safe-c['wake']):
            state=WAIT
        elif self.last is None:
            state=WAIT if now-self.start<c['grace'] else LOST
        elif now-self.last>=timeout:
            state=LOST if now>=self.safe else WAIT
            self.good=0
        elif self.lost is not None and self.good<2:
            state=LOST
        elif now-self.last>interval+c['margin']:state=LATE
        elif self.streak>=2 or (self.loss() or 0)>20:state=BAD
        else:state=OK
        if state==LOST and self.lost is None:
            self.drops+=1
            self.lost=now
            self.good=0
            self.timeline.append('lost')
        elif state in (OK,BAD) and self.lost is not None:
            self.recovery=round(now-self.lost,1)
            self.lost=None
        self.state=state
        return state

    def allowed(self,now,c,alive):
        if self.state!=LOST or self.good or now<self.safe or self.conflict:return False
        if self.last is None and alive is not False:return False
        if not c['confirm'] or alive is False:return True
        if self.confirm_at is None:self.confirm_at=now+c['second']
        return now>=self.confirm_at and self.last is not None

    def summary(self,now):
        return dict(state=self.state,age=None if self.last is None else max(0,round((self.pause if self.pause is not None else now)-self.last,1)),
            mean=round(fmean(self.gaps),2) if self.gaps else None,
            jitter=round(pstdev(self.gaps),2) if self.gaps else None,loss=self.loss(),
            total=self.total,late=self.delays,drops=self.drops,recovery=self.recovery,
            conflict=self.conflict,server=self.servers[-1][1][1] if self.servers else '')
