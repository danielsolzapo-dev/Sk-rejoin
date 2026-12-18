"""Self-contained loopback simulator. Never targets a running installation."""
import argparse, os, sys, time, tempfile, json, random, threading
from pathlib import Path
from contextlib import contextmanager
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPConnection
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))

def post(app,value,token='',key=None,mime='application/json'):
    conn=HTTPConnection('127.0.0.1',app.PORT,timeout=6)
    try:
        conn.request('POST','/heartbeat',value if isinstance(value,bytes) else json.dumps(value),
            {'X-Heartbeat-Key':app.KEY if key is None else key,'X-Heartbeat-Token':token,'Content-Type':mime})
        reply=conn.getresponse()
        return reply.status,json.loads(reply.read())
    finally:conn.close()

@contextmanager
def fixture(n):
    with tempfile.TemporaryDirectory() as tmp,patch.dict(os.environ,{'LOCALAPPDATA':tmp}):
        if 'app' in sys.modules:raise RuntimeError('Use um processo de testes isolado.')
        import app as a
        assert Path(tmp) in a.accounts.ROOT.parents
        a.accounts.accounts=lambda:[dict(userId=i,username='Demo'+str(i)) for i in range(1,n+1)]
        a.accounts.launch=lambda *args,**kw:(_ for _ in ()).throw(AssertionError('no live client'))
        a.record=lambda *args:None
        a.HB=h=a.heartbeat_monitor.Monitor(a)
        with a.heartbeat_service.bind(0,a.Handler) as server:
            a.PORT=server.server_port
            h.service=a.heartbeat_service.Supervisor(server,h)
            h.service.start()
            try:yield a
            finally:
                h.service.close()
                h.close()

def simulate(app,n,rounds,interval,loss,delay,sequence,seed=8):
    rng=random.Random(seed)
    start=time.monotonic()
    total=0
    with ThreadPoolExecutor(min(n,16)) as pool:
        for i in range(rounds):
            if i:time.sleep(interval+rng.uniform(0,delay))
            jobs=[]
            for uid in range(1,n+1):
                if rng.random()<loss:continue
                data=dict(userId=uid,session='fake',placeId=123)
                if sequence:data.update(seq=i,interval=max(1,interval),version=2)
                jobs.append(pool.submit(post,app,data))
            for job in jobs:
                result=job.result()
                assert result[0]==200,result
                total+=1
            with app.LOCK:app.HB.tick()
    print(f'{n} contas | {total} sinais aceitos | {time.monotonic()-start:.2f}s',flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--accounts',type=int,default=10,choices=range(1,501),metavar='1..500')
    p.add_argument('--rounds',type=int,default=3)
    p.add_argument('--interval',type=float,default=5)
    p.add_argument('--delay',type=float,default=0)
    p.add_argument('--loss',type=float,default=0)
    p.add_argument('--legacy',action='store_true')
    args=p.parse_args()
    with fixture(args.accounts) as a:
        a.HB.configure({'new':not args.legacy})
        simulate(a,args.accounts,args.rounds,args.interval,args.loss,args.delay,not args.legacy)
