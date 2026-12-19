"""Read-only Windows metrics. Calls run on the data worker."""
import ctypes as c
from ctypes import wintypes as w
import os
import shutil
import time
from .resources import psutil


class Memory(c.Structure):
    _fields_ = [('size',w.DWORD),('load',w.DWORD),('totals',c.c_ulonglong*7)]


class Counters(c.Structure):
    _fields_ = [('size',w.DWORD),('faults',w.DWORD),('peak',c.c_size_t),
                ('rss',c.c_size_t),('others',c.c_size_t*6)]


class Metrics:
    def __init__(self):
        self.last = None
        self.process = {}

    def system(self, detailed=True):
        kernel = c.windll.kernel32
        mem = Memory()
        mem.size = c.sizeof(mem)
        power = (c.c_ubyte*12)()
        data = {'battery':None, 'cpu':None, 'ram':None}
        if kernel.GetSystemPowerStatus(power) and power[0] in (0,1):
            data['battery'] = power[0]==0 and not power[1]&128
        if kernel.GlobalMemoryStatusEx(c.byref(mem)):data['ram']=mem.load
        idle,k,u = (c.c_ulonglong() for _ in range(3))
        if kernel.GetSystemTimes(c.byref(idle),c.byref(k),c.byref(u)):
            total = k.value+u.value
            if self.last and total>self.last[0]:
                data['cpu']=max(0,min(100,round(100*(1-(idle.value-self.last[1])/(total-self.last[0])))))
            self.last = total,idle.value
        if detailed:
            try:
                disk = shutil.disk_usage(os.environ.get('SystemDrive','C:')+os.sep)
                data['disk']=round(100*disk.used/disk.total)
            except OSError:pass
            if psutil and hasattr(psutil,'sensors_temperatures'):
                try:
                    sensors = psutil.sensors_temperatures()
                    values = [x.current for key,items in sensors.items() if 'cpu' in key.lower() for x in items if x.current]
                    if values:data['temp']=round(max(values))
                except (OSError,psutil.Error,NotImplementedError):pass
        return data

    def instances(self,engine):
        app = engine.app
        with app.LOCK:bindings=dict(app.BINDINGS)
        rows = {}
        kernel = c.WinDLL('kernel32')
        kernel.OpenProcess.restype = w.HANDLE
        kernel.CloseHandle.argtypes = [w.HANDLE]
        kernel.GetProcessTimes.argtypes = [w.HANDLE]+[c.POINTER(c.c_ulonglong)]*4
        memory = c.windll.psapi.GetProcessMemoryInfo
        memory.argtypes = [w.HANDLE,c.POINTER(Counters),w.DWORD]
        for uid,binding in bindings.items():
            pid,stamp=binding
            if psutil:
                engine.resources.sample(uid,binding,app.windows.same_process,0,0)
                history=engine.resources.samples.get(uid)
                if history and engine.resources.clients.get(uid,(None,))[0]==binding:
                    rows[uid]=history[-1]
                continue
            handle=kernel.OpenProcess(0x1010,False,pid)
            if not handle:continue
            try:
                times=[c.c_ulonglong() for _ in range(4)]
                if not kernel.GetProcessTimes(handle,*(c.byref(t) for t in times)) or times[0].value!=stamp:continue
                mem=Counters()
                if not memory(handle,c.byref(mem),c.sizeof(mem)):continue
                now,used=time.monotonic(),(times[2].value+times[3].value)/1e7
                prior=self.process.get(binding)
                self.process[binding]=now,used
                pct=100*(used-prior[1])/max(.001,now-prior[0])/(os.cpu_count() or 1) if prior else None
                rows[uid]=mem.rss/1048576,pct
            finally:
                kernel.CloseHandle(handle)
        self.process={k:v for k,v in self.process.items() if k in bindings.values()}
        return rows


class Rules:
    def __init__(self):
        self.high = {}
        self.last = None

    def active(self, settings, sample, now, clock):
        if self.last is None or now-self.last>15:self.high.clear()
        self.last=now
        start,end=settings['start'],settings['end']
        active = settings['schedule'] and (start<=clock<end if start<end else clock>=start or clock<end)
        active |= settings['battery'] and bool(sample.get('battery'))
        for key in ('cpu','ram'):
            limit=settings[key]
            value=sample.get(key)
            if limit and value is not None and value>limit:
                active |= now-self.high.setdefault(key,now)>=60
            else:self.high.pop(key,None)
        return active
