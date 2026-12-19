"""Offline checks of the real queue with fake Windows and Roblox adapters."""
import os,sys,tempfile,time,threading
from pathlib import Path
from unittest.mock import Mock,patch
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))


def check(tmp):
    import app as a
    from features.connection import Connection,window,ram_suggestion
    assert Path(tmp) in a.accounts.ROOT.parents
    store=SimpleNamespace(data=dict(groups={'g':{}},members={'1':'g','3':'g'}))
    engine=SimpleNamespace(root=a.accounts.ROOT,store=store,on=lambda k:False,signal=Mock(),
                           poll=lambda _:False,decision=lambda *_:None)
    a.FEATURES=engine
    engine.connection=c=Connection(engine)
    assert c.data==dict(slots=1,interval=0,windows=[],servers={})
    c.save(windows=[window('g','23:00','02:00'),window('','00:00','01:00')],servers={'1':2})
    assert Connection(engine).data==c.data
    ids={1:{},2:{},3:{}}
    c.update(ids,10,'23:00')
    assert c.held=={1,3}
    c.update(ids,11,'00:00')
    assert c.held=={1,2,3}
    c.update(ids,12,'01:00')
    assert c.held=={1,3}
    c.update(ids,13,'02:00')
    assert c.resume=={1:13,3:18} and engine.signal.call_count==4
    for change in [dict(slots=0),dict(interval=601),dict(servers={'1':6})]:
        try:c.save(**change)
        except ValueError:pass
        else:raise AssertionError(change)
    def memory(ptr):
        ptr._obj.totals[1]=8*2**30
        return True
    with patch('features.connection.c.windll.kernel32.GlobalMemoryStatusEx',memory):
        assert ram_suggestion()==(8,3)
    c.save(interval=10)
    c.last=7
    assert c.remaining(15)==2 and c.remaining(20)==0
    c.last=None
    c.resume.clear()
    a.HB=None
    a.record=Mock()
    a.accounts.accounts=lambda:[dict(userId=i,username=str(i)) for i in ids]
    a.GLOBAL_FPS.before_open=Mock()
    a.block_enabled=lambda:False
    a.windows.same_process=lambda *_:False
    a.windows.running=lambda:set()
    a.windows.process_stamp=lambda pid:42
    a.wait_new_pid=lambda _:100+len(calls)
    a.REJOIN={1:dict(attempts=0,max_attempts=3,delay=30,next=0,place=10)}
    a.LIVE[1]=beat=dict(place=10,jobId='job-1',received=time.monotonic()-100,session='old')
    with patch('features.connection.time.strftime',return_value='23:30'),patch.object(a,'start_job') as start:
        a.watch_once()
        assert not start.called and not a.REJOIN[1]['attempts']
    c.save(windows=[],interval=0)
    c.update({},time.monotonic())
    assert not c.preferred(1,10,beat,True) and not c.preferred(1,11,beat,False)
    assert not c.preferred(2,10,beat,False) and not c.preferred(1,10,{},False)
    calls=[]
    def launch(name,place,job='',before_open=None):
        assert before_open()
        calls.append((int(name),job))
    a.accounts.launch=launch
    def wait():
        deadline=time.monotonic()+5
        while a.BUSY and time.monotonic()<deadline:time.sleep(.01)
        assert not a.BUSY and not a.WAITING
    def compact(pid,*_):
        uid,job=calls[pid-101]
        if not job:a.LIVE[uid]=dict(received=time.monotonic(),place=10,session=str(pid))
    a.windows.compact=compact
    a.start_job(dict(ids=[1],place=10,recover=True))
    wait()
    assert calls==[(1,'job-1'),(1,'job-1'),(1,'')] and a.STATUS[1]=='Online',calls
    assert a.GLOBAL_FPS.before_open.call_count==3
    # A classic fault clears LIVE. A closed PID may retry only after cooldown, with the same profile.
    calls.clear()
    a.BINDINGS.clear()
    a.BINDINGS[1]=(101,42)
    a.LIVE[1]=dict(beat,errorCode=773,received=time.monotonic())
    a.watch_once()
    wait()
    assert not a.LIVE and calls==[(1,'job-1')]
    a.watch_once()
    assert len(calls)==1 and not a.BUSY
    for i in range(2):
        a.REJOIN[1]['next']=0
        a.watch_once()
        wait()
    assert calls==[(1,'job-1'),(1,'job-1'),(1,'')] and a.REJOIN[1]['attempts']==3,calls
    assert not c.closed and a.STATUS[1]=='Online'
    # PID discovery remains serial. Two confirmed bindings may wait concurrently.
    calls.clear()
    a.LIVE.clear()
    a.BINDINGS.clear()
    c.save(slots=2)
    gate=threading.Event()
    overlap=[]
    def concurrent(pid,*args):
        if pid==101:overlap.append(gate.wait(2))
        if pid==102:gate.set()
        compact(pid,*args)
    a.windows.compact=concurrent
    a.start_job(dict(ids=[1,2,3],place=10,limit=3))
    wait()
    assert overlap==[True] and calls==[(1,''),(2,''),(3,'')]
    assert all(a.BINDINGS[i]==(100+i,42) and a.STATUS[i]=='Online' for i in ids)
    # Offline integration with the existing Discord status formatter.
    from discord_control import DiscordController
    payload,_=DiscordController._status_payload(dict(accounts=[dict(age=1)],waiting=a.WAITING,rejoin=len(a.REJOIN)))
    fields=payload['embeds'][0]['fields']
    assert fields[1]['value']=='0' and fields[2]['value']=='1'
    print('PASS maintenance, midnight, groups, overlap, delays, validation, RAM, BLOCK, server fallback, FPS, queue and PID')


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp,patch.dict(os.environ,LOCALAPPDATA=tmp):check(tmp)
