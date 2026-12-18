"""Authenticated backup of allowlisted local preferences. No session material."""
import json
import re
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

def validate(data):
    for section,fields in FIELDS.items():
        for key,row in data.get(section,{}).items():
            if not key or set(row)!=set(fields):raise ValueError()
            for field,value in row.items():
                if field in ('favorite','collapsed'):
                    if type(value)!=bool:raise ValueError()
                elif field in ('place','order','uses','used'):
                    if type(value) not in (float,int) or not 0<=value<10**16:raise ValueError()
                    if field=='place' and (not value or type(value)!=int):raise ValueError()
                elif not isinstance(value,str) or len(value)>500:raise ValueError()
            if section=='notes' and not key.isdecimal():raise ValueError()
            color=row.get('color','')
            if (color or section=='groups') and not re.fullmatch('#[0-9A-Fa-f]{6}',color):raise ValueError()
    for row in data.get('profiles',{}).values():
        if not 1<=row.get('max_attempts',1)<=20 or not 10<=row.get('delay',10)<=3600:raise ValueError()
    ui=data.get('ui',{})
    for k in ('columns','favoritesV1','orderV1','destinations'):
        if not isinstance(ui.get(k,[]),list):raise ValueError()
    for k in ('widths','cardsV1'):
        if not isinstance(ui.get(k,{}),dict):raise ValueError()
    for k in ('theme','viewV1','customAccent','animationIntensity'):
        if not isinstance(ui.get(k,''),str):raise ValueError()
    for k in ('orderV1','favoritesV1','columns'):
        if any(not isinstance(x,str) for x in ui.get(k,[])):raise ValueError()
    if any(type(x) not in (int,bool,str) for x in data.get('general',{}).values()):raise ValueError()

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
        validate(result)
        return result
    except Exception:
        time.sleep(1)
        raise ValueError('Não foi possível abrir o backup.') from None

