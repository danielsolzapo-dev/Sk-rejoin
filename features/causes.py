"""Prefer explicit client signals; never infer a kick from a timeout."""
import random

def classify(row):
    if row.get('offline'):return 'internet',1
    code=row.get('errorCode')
    text=' '.join(str(row.get(k) or '') for k in ('connection','status','logSignal')).casefold()
    if row.get('sessionExpired') or any(x in text for x in ('sessão expirada','session expired','reautenticar')):
        return 'sessão expirada',.99
    if code==267 or 'kicked' in text or 'expulso' in text:return 'kick',.95
    if code==772 or 'servidor cheio' in text or 'server is full' in text:return 'servidor cheio',.95
    if 'server shutdown' in text or 'servidor encerrado' in text:return 'servidor encerrado',.95
    if row.get('processClosed'):return 'processo fechado',.95
    if row.get('age') is None or row['age']>=20:return 'sem Heartbeat',.8
    return 'desconhecida',0

def strategy(cause,attempts,limit):
    if cause in ('internet','sessão expirada') or attempts>=limit:return None
    if cause=='kick':return 60 if attempts<3 else None
    if cause in ('servidor cheio','servidor encerrado'):
        return min(15,random.uniform(5,7)*2**min(attempts,3))
    if cause=='processo fechado':return 0 if attempts==0 else min(3600,10*2**min(attempts,9))
    return -1

def signal(logdir,pid):
    # Only accept an unambiguous PID-specific file. Never return log lines.
    try:
        files=list(logdir.glob('*_'+str(pid)+'_*.log'))
        if len(files)!=1:return ''
        import time
        if time.time()-files[0].stat().st_mtime>60:return ''
        with files[0].open('rb') as f:
            f.seek(max(0,files[0].stat().st_size-8192))
            data=f.read().lower()
        for word in ('server shutdown','server is full','kicked','session expired'):
            if word.encode() in data:return word
    except OSError:pass
    return ''

