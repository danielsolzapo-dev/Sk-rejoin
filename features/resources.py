from collections import defaultdict,deque
import time
try:
    import psutil
except ImportError:
    psutil=None

class Sampler:
    def __init__(self):
        self.clients={}
        self.samples=defaultdict(lambda:deque(maxlen=30))
        self.high={}
        self.sent={}

    def sample(self,uid,binding,same,ram,cpu):
        if not psutil or not binding or not same(*binding):return
        try:
            if uid not in self.clients or self.clients[uid][0]!=binding:
                self.clients[uid]=(binding,psutil.Process(binding[0]))
                self.samples[uid].clear()
                self.high.pop(uid,None)
            proc=self.clients[uid][1]
            mb=proc.memory_info().rss/1048576
            pct=proc.cpu_percent(None)/(psutil.cpu_count() or 1)
            self.samples[uid].append((mb,pct))
            now=time.monotonic()
            if (ram and mb>ram) or (cpu and pct>cpu):
                if now-self.high.setdefault(uid,now)>=60 and now-self.sent.get(uid,-1000)>=600:
                    self.sent[uid]=now
                    return True
            else:self.high.pop(uid,None)
        except psutil.Error:self.clients.pop(uid,None)

