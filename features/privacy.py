import hashlib
import hmac
import secrets
import time
import re

def mask(value,kind='name'):
    text=str(value)
    if not text:return ''
    return '•••'+text[-3:] if kind=='id' else text[:2]+'••••'

def safe(text):
    text=str(text)
    if re.search(r'(?i)cookie|webhook|token|password|senha|authorization|\.roblosecurity|bearer\s|https?://',text):
        return '[conteúdo protegido]'
    return re.sub(r'(?i)[a-z]:[\\/][^\r\n]*|[a-z0-9_+\-=./]{30,}','•••',text)

def scrub(text,rows):
    text=safe(text)
    for r in rows:
        name=r.get('username')
        if name:text=re.sub(re.escape(name),lambda m:mask(name),text,flags=re.I)
        for key in ('jobId','userId','place'):
            value=str(r.get(key) or '')
            if value:text=re.sub(r'(?<!\w)'+re.escape(value)+r'(?!\w)',lambda m:mask(value,'id'),text)
    return re.sub(r'\b\d{5,}\b',lambda m:mask(m.group(),'id'),text)

def derive(value,salt):
    return hashlib.scrypt(value.encode(),salt=bytes.fromhex(salt),n=16384,r=8,p=1).hex()

def create(value):
    if not (value.isdigit() and 4<=len(value)<=8 or len(value)>=8):
        raise ValueError('Use 4 a 8 dígitos ou senha de pelo menos 8 caracteres.')
    salt=secrets.token_hex(16)
    return dict(salt=salt,digest=derive(value,salt),errors=0,until=0)

def verify(pin,value):
    if time.time()<pin.get('until',0):return False
    if hmac.compare_digest(derive(value,pin['salt']),pin['digest']):
        pin.update(errors=0,until=0)
        return True
    n=pin.get('errors',0)+1
    pin['errors']=n
    if n%5==0:pin['until']=time.time()+30*2**min(12,n//5-1)
    return False

