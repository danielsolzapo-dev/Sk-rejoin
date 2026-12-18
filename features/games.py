import time
from io import BytesIO
try:
    from PIL import Image,ImageOps
except ImportError:
    Image=None
from .network import get
from .storage import load,write,atomic

def names(root,ids):
    path=root/'cache'/'names.json'
    cache=load(path)
    need=[i for i in ids[:100] if time.time()-cache.get(str(i),{}).get('time',0)>86400]
    if need:
        for r in get('https://users.roblox.com/v1/users',{'userIds':need,'excludeBannedUsers':True})['data']:
            cache[str(r['id'])]=dict(time=time.time(),name=r['displayName'])
        write(path,cache)
    return {uid:cache.get(str(uid),{}).get('name','') for uid in ids}

def game(root,place):
    if Image is None:return f'Place {place}',None
    path=root/'cache'/'games'/(str(int(place))+'.json')
    item=load(path)
    now=time.time()
    if now>=item.get('expires',0):
        item=dict(name='',expires=now+3600)
        try:
            universe=int(get(f'https://apis.roblox.com/universes/v1/places/{place}/universe')['universeId'])
            item['name']=get(f'https://games.roblox.com/v1/games?universeIds={universe}')['data'][0]['name']
            url=get(f'https://thumbnails.roblox.com/v1/games/icons?universeIds={universe}&size=150x150&format=Png')['data'][0]['imageUrl']
            atomic(path.with_suffix('.png'),get(url,raw=True))
            item['expires']=now+604800
        except Exception:pass
        write(path,item)
    try:
        with Image.open(path.with_suffix('.png')) as src:
            img=ImageOps.fit(src.convert('RGB'),(150,150))
    except OSError:img=None
    return item.get('name') or f'Place {place}',img
