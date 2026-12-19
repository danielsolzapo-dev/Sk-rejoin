"""Policy for reconnection and bounded overlap. No credentials or job IDs on disk."""
import re
import time
from pathlib import Path
from .storage import load,write
from .system_monitor import Memory
import ctypes as c

DEFAULT=dict(slots=1,interval=0,servers={},windows=[])
CLOCK=r'(?:[01]\d|2[0-3]):[0-5]\d'
JOB=r'[a-zA-Z0-9-]{1,80}'


def number(value,low,high):
    if isinstance(value,bool) or not str(value).isascii() or not str(value).isdigit():raise ValueError()
    result=int(value)
    if not low<=result<=high:raise ValueError()
    return result


def window(group,start,end):
    if not isinstance(group,str) or not re.fullmatch(CLOCK,start) or not re.fullmatch(CLOCK,end) or start==end:
        raise ValueError()
    return dict(group=group,start=start,end=end)


def inside(item,clock):
    a,b=item['start'],item['end']
    return a<=clock<b if a<b else clock>=a or clock<b


def validate(data):
    rules=[window(v['group'],v['start'],v['end']) for v in data['windows']]
    servers={str(number(k,1,10**16-1)):number(v,1,5) for k,v in data['servers'].items()}
    return dict(slots=number(data['slots'],1,20),interval=number(data['interval'],0,600),
                servers=servers,windows=rules)


def ram_suggestion():
    mem=Memory()
    mem.size=c.sizeof(mem)
    if not c.windll.kernel32.GlobalMemoryStatusEx(c.byref(mem)):return None
    gb=mem.totals[1]/2**30
    return round(gb,1),max(1,min(5,int((gb-2)//2)))


class Connection:
    def __init__(self,engine):
        self.engine=engine
        self.path=Path(engine.root)/'connection-v1.json'
        try:self.data=validate({**DEFAULT,**load(self.path)})
        except (ValueError,TypeError,KeyError,AttributeError):self.data=validate(DEFAULT)
        self.suspended=False
        self.current=set()
        self.held=set()
        self.resume={}
        self.last=None
        self.attempts={}
        self.closed={}

    def retry_target(self,uid,policy):
        owner,target=self.closed.get(uid,(None,None))
        return target if policy is not None and owner is policy else None

    def save(self,**changes):
        next_data=validate({**self.data,**changes})
        write(self.path,next_data)
        self.data=next_data

    def scopes(self,clock):
        groups=self.engine.store.data['groups']
        return {r['group'] for r in self.data['windows'] if inside(r,clock)
                and (not r['group'] or r['group'] in groups)}

    def affected(self,uid,scopes):
        return '' in scopes or self.engine.store.data['members'].get(str(uid)) in scopes

    def update(self,policies,now,clock=None):
        self.closed={k:v for k,v in self.closed.items() if policies.get(k) is v[0]}
        scopes=self.scopes(clock or time.strftime('%H:%M'))
        for entering,changes in ((True,scopes-self.current),(False,self.current-scopes)):
            for key in sorted(changes):
                area='do grupo' if key else 'global'
                text=f'Manutenção {area} '+('iniciada · reconexão automática suspensa' if entering else 'encerrada · retomada escalonada')
                self.engine.signal('Informação',text)
        held={uid for uid in policies if self.affected(uid,scopes)}
        self.resume={k:v for k,v in self.resume.items() if k in policies and k not in held and v>now}
        released=sorted((self.held-held)&policies.keys())
        delay=max(5,self.data['interval'])
        for i,uid in enumerate(released):
            self.resume[uid]=now+i*delay
        self.current,self.held=scopes,held

    def paused(self,uid):
        return (self.suspended or uid in self.held or self.affected(uid,self.scopes(time.strftime('%H:%M')))
                or self.resume.get(uid,0)>time.monotonic())

    def remaining(self,now):
        return max(0,self.data['interval']-(now-self.last)) if self.last is not None else 0

    def preferred(self,uid,place,beat,blocked):
        limit=self.data['servers'].get(str(uid))
        if not limit or blocked or not beat or beat.get('place')!=place:return ''
        job=beat.get('jobId')
        if not isinstance(job,str) or not re.fullmatch(JOB,job) or beat.get('failedJobId')==job:return ''
        return job

    def route(self,uid,job):
        if not job:return ''
        previous,count=self.attempts.get(uid,('',0))
        if previous!=job:count=0
        if count>=self.data['servers'].get(str(uid),0):return ''
        return job

    def sent(self,uid,job):
        self.last=time.monotonic()
        if job:
            previous,count=self.attempts.get(uid,('',0))
            self.attempts[uid]=(job,count+1 if previous==job else 1)
        else:self.attempts.pop(uid,None)


class Pending:
    """One PID discovery at a time. Only post-binding confirmations overlap."""
    def __init__(self):
        self.tasks=[]

    def admit(self,limit,cancel):
        while True:
            self.tasks=[t for t in self.tasks if t.is_alive()]
            if cancel.is_set():return False
            if len(self.tasks)<limit:return True
            self.tasks[0].join(.2)

    def finish(self):
        for task in self.tasks:task.join()
