"""Loopback API contract, with a disposable source and no Roblox sessions."""
from pathlib import Path
import sys,threading,time,contextlib,http.client,json
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from types import SimpleNamespace as Obj
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import tracker_read as t

now=time.monotonic()
app=Obj(LOCK=threading.RLock(),LIVE={12:dict(received=now,since=now-10,place=91,jobId='demo',session='forbidden')},
        accounts=Obj(accounts=lambda:[dict(userId=12,username='Example',password='forbidden')]),
        HB=None,BINDINGS={},STATUS={},KEY='temporary')
class Handler(BaseHTTPRequestHandler):
    def local(self):return True
    def log_message(self,*a):pass
    def do_GET(self):t.serve(self,app)
    def reply(self,code,value):
        self.send_response(code)
        self.end_headers()
        self.wfile.write(json.dumps(value).encode())

def run():
    t.hub=Obj(hidden_data=False,locked=False)
    with ThreadingHTTPServer(('127.0.0.1',0),Handler) as srv:
        threading.Thread(target=srv.serve_forever,daemon=True).start()
        def get(key=app.KEY):
            with contextlib.closing(http.client.HTTPConnection('127.0.0.1',srv.server_port,timeout=2)) as c:
                c.request('GET',t.ROUTE,headers={'X-Heartbeat-Key':key})
                r=c.getresponse()
                return r.status,json.loads(r.read())
        assert get()[0]==404
        t.enabled=True
        assert get('invalid')[0]==401
        status,data=get()
        assert status==200 and data['accounts'][0]['state']=='Saudável'
        assert 'forbidden' not in str(data) and app.KEY not in str(data)
        t.hub.hidden_data=True
        assert get()[1]['accounts'][0]['username']==''
        app.HB=Obj(c={'new':True},signals={12:Obj(summary=lambda now:dict(age=12,state='Instável',loss=8))})
        assert get()[1]['accounts'][0]['loss']==8
        t.requests[:]=[time.monotonic()]*30
        assert get()[0]==429
        srv.shutdown()
    print('PASS disabled, local GET, invalid key, privacy, allowlist, classic, v2, rate limit')

if __name__=='__main__':run()
