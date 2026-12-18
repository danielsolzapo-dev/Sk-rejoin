import time
from uuid import uuid4

def save(items,place,name='',note='',icon='◆',favorite=False,key=None):
    if not str(place).isascii() or not str(place).isdecimal() or not 0<int(place)<10**16:raise ValueError()
    key=key or uuid4().hex
    row=items.setdefault(key,dict(uses=0,used=0))
    row.update(place=int(place),name=name.strip()[:80],note=note[:500],icon=icon[:8],favorite=favorite)
    return key

def choose(row):
    row.update(uses=row['uses']+1,used=time.time())
    return str(row['place'])

def ordered(items,query,sort):
    return sorted((k for k,r in items.items() if query.casefold() in (r['name']+' '+str(r['place'])+' '+r['note']).casefold()),
        key=lambda k:(-items[k]['favorite'] if sort=='Favoritos' else -items[k]['used'] if sort=='Recentes' else 0,items[k]['name'].casefold()))

