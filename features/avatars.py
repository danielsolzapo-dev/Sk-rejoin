"""Public thumbnails. This module runs outside Tk and never opens an account session."""
from io import BytesIO
import json
import time
import threading
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import build_opener, HTTPRedirectHandler
try:
    from PIL import Image, ImageOps, ImageDraw, ImageChops
except ImportError:
    Image = None
from .network import retry_delay
from .storage import atomic

TTL = 86400
_lock = threading.Lock()
_resume = 0
_failures = 0

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None

class Limited(Exception):
    pass

def get(url, raw=False):
    global _resume, _failures
    parts = urlsplit(url)
    allowed = (parts.hostname or '').endswith('.rbxcdn.com') if raw else parts.hostname == 'thumbnails.roblox.com'
    if not allowed or parts.scheme != 'https' or parts.username is not None or parts.port not in (None,443):
        raise ValueError('invalid host')
    with _lock:
        if time.monotonic() < _resume:
            raise Limited()
    try:
        with build_opener(NoRedirect).open(url, timeout=4) as response:
            data = response.read(3000001)
            if len(data)>3000000:
                raise ValueError()
    except HTTPError as error:
        if error.code != 429:
            raise
        with _lock:
            _failures = min(8, _failures+1)
            delay = max(2**_failures, retry_delay(error, _failures))
            _resume = max(_resume,time.monotonic()+delay)
        raise Limited() from error
    with _lock:
        if not raw:
            _failures = 0
    return data if raw else json.loads(data)

def crop(data, size=150, body=False):
    with Image.open(BytesIO(data), formats=['PNG']) as src:
        if src.width*src.height>2048000:
            raise ValueError()
        img = ImageOps.fit(src.convert('RGBA'),(size,size))
        if not body:
            mask = Image.new('L',img.size)
            ImageDraw.Draw(mask).ellipse((0,0,size-1,size-1),fill=255)
            img.putalpha(ImageChops.multiply(img.getchannel('A'),mask))
        return img

def clear(root):
    for path in (root/'cache'/'avatars').glob('*.png'):
        path.unlink(missing_ok=True)

def batch(root, ids, body=False, cancelled=lambda:False):
    """Return each image or failure state and its remaining lifetime."""
    size = 420 if body else 150
    folder = root/'cache'/'avatars'
    found, missing = {}, {}
    for uid in list(dict.fromkeys(ids))[:100]:
        if cancelled():
            return {}
        path = folder/f'{int(uid)}-{size}.png'
        found[uid] = ('Error', 300)
        if Image is None:
            continue
        try:
            age = time.time()-path.stat().st_mtime
            if 0 <= age < TTL:
                found[uid] = (crop(path.read_bytes(),size,body),TTL-age)
                continue
        except Exception:
            pass
        missing[uid] = path
    if not missing or cancelled():
        return found
    kind = 'avatar' if body else 'avatar-headshot'
    query = ','.join(map(str,missing))
    url = f'https://thumbnails.roblox.com/v1/users/{kind}?userIds={query}&size={size}x{size}&format=Png'
    try:
        for item in get(url)['data']:
            if cancelled():
                return {}
            uid = item.get('targetId')
            if uid not in missing:
                continue
            state = item.get('state')
            if state != 'Completed':
                found[uid] = ('Pending',4) if state=='Pending' else ('Error',900)
                missing.pop(uid)
                continue
            try:
                data = get(item['imageUrl'],raw=True)
                img = crop(data,size,body)
                if cancelled():
                    return {}
                found[uid] = (img,TTL)
                atomic(missing[uid],data)
            except Limited:
                raise
            except Exception:
                pass
            missing.pop(uid)
    except Limited:
        for uid in missing:
            found[uid] = ('Limited',max(2,_resume-time.monotonic()))
    except Exception:
        pass
    return found
