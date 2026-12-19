from copy import deepcopy
from collections import deque
import time

class History:
    def __init__(self):
        self.clear()

    def clear(self):
        self.previous=deque(maxlen=50)
        self.future=deque(maxlen=50)
        self.base=None

    def track(self,data,title):
        now=time.monotonic()
        if self.base is not None and self.base!=data:
            if self.previous and title==self.previous[-1][0] and now-self.previous[-1][3]<.5:
                _,before,_,_=self.previous.pop()
            else:before=self.base
            self.previous.append((title,before,deepcopy(data),now))
            self.future.clear()
        self.base=deepcopy(data)

    def mode(self,before,after):
        self.previous.append(('@mode',deepcopy(before),deepcopy(after),time.monotonic()))
        self.future.clear()

    def move(self,redo):
        src,dst=(self.future,self.previous) if redo else (self.previous,self.future)
        if src:
            entry=src.pop()
            dst.append(entry)
            if entry[0]=='@mode':return entry[0],None
            self.base=deepcopy(entry[2 if redo else 1])
            return entry[0],deepcopy(self.base)
