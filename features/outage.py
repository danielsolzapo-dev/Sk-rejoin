import time
from heartbeat.health import recent as signal_recent
from collections import Counter
class Outage:
    def __init__(self):
        self.down={}
        self.last=-1000
        self.active=False
        self.prev=set()
    def observe(self,rows,offline,opts,now=None):
        now=time.monotonic() if now is None else now
        pool={r['userId']:r for r in rows if r.get('rejoin')}
        ok={uid for uid,r in pool.items() if signal_recent(r) and not r.get('errorCode')}
        if offline:
            self.prev=ok
            self.down.clear()
            self.active=False
            return
        for uid in self.prev-ok:
            if uid in pool:self.down[uid]=now
        self.prev=ok
        self.down={u:t for u,t in self.down.items() if u in pool and u not in ok}
        recent=[u for u,t in self.down.items() if now-t<=60]
        if self.active and not self.down:
            self.active=False
            return 'Normalizado'
        if not self.active and now-self.last>=600 and len(recent)>=opts.get('minDown',3) and 100*len(recent)>=opts.get('percent',40)*len(pool):
            self.active=True
            self.last=now
            cause=Counter(pool[u].get('cause','desconhecida') for u in recent).most_common(1)[0][0]
            return f'Queda em massa · {len(recent)} contas · {cause}'
