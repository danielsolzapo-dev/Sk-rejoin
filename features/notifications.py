import time
from datetime import datetime
from .privacy import safe

def quiet(options,now=None,prefix=''):
    if options.get(prefix+'silent'):return True
    start=options.get(prefix+'from','')
    end=options.get(prefix+'to','')
    if not start or not end:return False
    t=(now or datetime.now()).strftime('%H:%M')
    return start<=t<end if start<=end else t>=start or t<end

def append(items,kind,uid,title,text='',now=None):
    now=time.time() if now is None else now
    title,text=safe(title),safe(text)
    for i in items:
        if now-i['time']<=60 and (kind,uid,title,text)==(i['kind'],i['uid'],i['title'],i['text']):
            i.update(count=i['count']+1,read=False)
            return False
    items.insert(0,dict(id=time.time_ns(),time=now,uid=uid,kind=kind,title=title,text=text,count=1,read=False))
    del items[200:]
    return True

