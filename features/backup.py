"""Authenticated backup of allowlisted local preferences. No session material."""
import json
import os
import zlib
import hashlib
import time
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from .storage import atomic
HEADER=b'SKR1:scrypt-16384-8-1:'
UI='theme customAccent effectsEnabled animationIntensity columns widths destinations compact orderV1 favoritesV1 cardsV1 viewV1'.split()
PROFILE='place width height limit fps delay max_attempts'.split()
GENERAL='economy width height place limit blockACC'.split()
FIELDS={'groups':('name','color','order','collapsed'),'notes':('alias','note','color'),
        'library':('name','place','favorite','note','uses','used','icon')}

def subset(source,keys):
    return {k:v for k,v in source.items() if k in keys}

def sanitize(obj):
    out={}
    for name,fields in FIELDS.items():
        if name in obj:
            out[name]={str(k):subset(v,fields) for k,v in obj[name].items() if isinstance(v,dict)}
    if 'members' in obj:out['members']={k:v for k,v in obj['members'].items() if k.isdecimal() and isinstance(v,str)}
    if 'profiles' in obj:
        out['profiles']={k:{a:b for a,b in subset(v,PROFILE).items() if type(b)==int}
                         for k,v in obj['profiles'].items() if k.isdecimal()}
    for k,fields in [('ui',UI),('general',GENERAL)]:
        if k in obj:out[k]=subset(obj[k],fields)
    return out

def cipher(password,salt):
    return AESGCM(hashlib.scrypt(password.encode(),salt=salt,n=16384,r=8,p=1,dklen=32))

def export(path,password,obj):
    if len(password)<8:raise ValueError('Senha curta')
    salt,nonce=os.urandom(16),os.urandom(12)
    header=HEADER+salt+nonce
    raw=json.dumps(dict(schema_version=1,data=sanitize(obj))).encode()
    if len(raw)>16000000:raise ValueError('Arquivo grande')
    atomic(path,header+cipher(password,salt).encrypt(nonce,zlib.compress(raw),header))

def read(path,password):
    try:
        if path.stat().st_size>17000000:raise ValueError()
        buf=path.read_bytes()
        n=len(HEADER)
        if not buf.startswith(HEADER):raise ValueError()
        payload=cipher(password,buf[n:n+16]).decrypt(buf[n+16:n+28],buf[n+28:],buf[:n+28])
        d=zlib.decompressobj()
        obj=json.loads(d.decompress(payload,16000001))
        if not d.eof or obj['schema_version']!=1 or not isinstance(obj['data'],dict):raise ValueError()
        result=sanitize(obj['data'])
        if result!=obj['data']:raise ValueError()
        return result
    except Exception:
        time.sleep(1)
        raise ValueError('Não foi possível abrir o backup.') from None

