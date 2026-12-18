from io import BytesIO
from PIL import Image, ImageOps, ImageDraw
import time
from .network import get
from .storage import atomic

def crop(data,size=96):
    with Image.open(BytesIO(data)) as src:
        if src.width*src.height>2048000:raise ValueError()
        img=ImageOps.fit(src.convert('RGBA'),(size,size))
        mask=Image.new('L',(size,size))
        ImageDraw.Draw(mask).ellipse((0,0,size-1,size-1),fill=255)
        img.putalpha(mask)
        return img

def batch(root,ids):
    found={}
    missing=[]
    for uid in ids[:100]:
        path=root/'cache'/'avatars'/(str(int(uid))+'.png')
        try:
            if time.time()-path.stat().st_mtime>=86400:raise OSError()
            found[uid]=crop(path.read_bytes())
        except (ValueError,OSError):missing.append(uid)
    if missing:
        try:
            url='https://thumbnails.roblox.com/v1/users/avatar-headshot?userIds='+','.join(map(str,missing))+'&size=150x150&format=Png&isCircular=false'
            for result in get(url)['data']:
                uid=result.get('targetId')
                if uid not in missing or not result.get('imageUrl'):continue
                try:
                    buf=get(result['imageUrl'],raw=True)
                    found[uid]=crop(buf)
                    atomic(root/'cache'/'avatars'/(str(uid)+'.png'),buf)
                except Exception:continue
        except Exception:pass
    return found

