import json
import time
import threading
import urllib.request
import urllib.error
from email.utils import parsedate_to_datetime
from urllib.parse import urlsplit

_lock=threading.Lock()
_next={}
def retry_delay(error,n):
    value=error.headers.get('Retry-After')
    if value is None:
        try:value=json.loads(error.read(4096))['retry_after']
        except Exception:return 2**n
    try:return max(1,float(value))
    except (ValueError,TypeError):
        try:return max(1,parsedate_to_datetime(value).timestamp()-time.time())
        except Exception:return 2**n

def get(url,payload=None,raw=False):
    u=urlsplit(url)
    if u.scheme!='https' or not u.hostname.endswith(('.roblox.com','.rbxcdn.com')):raise ValueError()
    key=u.hostname+('/universes' if '/universes/' in u.path else u.path)
    for n in range(3):
        while True:
            with _lock:
                now=time.monotonic()
                delay=_next.get(key,0)-now
                if delay<=0:
                    _next[key]=now+(0.2 if raw else 1.05)
                    break
            if delay>60:raise TimeoutError()
            time.sleep(delay)
        try:
            req=urllib.request.Request(url,data=json.dumps(payload).encode() if payload else None,headers={'Content-Type':'application/json'})
            with urllib.request.urlopen(req,timeout=4) as res:
                buf=res.read(3000001)
                if len(buf)>3000000:raise ValueError()
                return buf if raw else json.loads(buf)
        except urllib.error.HTTPError as exc:
            if exc.code!=429 and exc.code<500:raise
            delay=retry_delay(exc,n)
        except OSError:delay=2**n
        with _lock:_next[key]=max(_next.get(key,0),time.monotonic()+delay)
    raise OSError()

