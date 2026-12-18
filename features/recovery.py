import time
from .storage import load, write

def pending(path,now=None):
    s=load(path)
    now=time.time() if now is None else now
    if (s.get('clean') is False and isinstance(s.get('time'),(float,int))
            and 0<=now-s['time']<86400 and isinstance(s.get('active'),list)
            and all(type(x)==int for x in s['active'])):
        return s

def snapshot(path,rows,queue,clean=False):
    write(path,dict(time=time.time(),clean=clean,
        active=[r['userId'] for r in rows if r.get('rejoin')],
        paused=[r['userId'] for r in rows if not r.get('rejoin')],
        connected=[r['userId'] for r in rows if r.get('connected') is not None],
        queue=[v for v in queue if type(v)==int]))

