import socket
import random
import time

def check():
    for host in ('www.roblox.com','1.1.1.1'):
        try:
            with socket.create_connection((host,443),timeout=2):return True
        except OSError:pass
    return False

class Link:
    def __init__(self):
        self.offline=False
        self.count=0
        self.since=None
        self.last=0
        self.next=0
        self.checking=False

    def result(self,ok,now,profiles):
        self.checking=False
        self.count=self.count+1 if ok==self.offline else 0
        self.next=now+(10 if ok and not self.offline else 3)
        if self.count<2:return
        self.count=0
        self.offline=not ok
        if not ok:
            self.since=now
            return 'Internet caiu'
        resume=now+random.uniform(5,10)
        for policy in profiles.values():
            policy['next']=resume+max(0,policy['next']-self.since)
            policy['resume_after']=policy['next']
            resume+=random.uniform(3,10)
        self.since=None
        return 'Internet restaurada'

    def blocked(self):
        return self.offline or self.checking

