import json
import time
import urllib.request
import urllib.error
from .privacy import safe
from .network import retry_delay

TYPES=('Erro','Reconexão OK','Falha de reconexão','Queda em massa','Atualização','Internet','Reautenticar')

def send(text):
    import discord_control as dc
    url=dc.load_config().get('webhook_url','')
    if not url:raise ValueError('Sem webhook')
    dc._validate_webhook(url)
    msg=json.dumps({'content':safe(text)[:1800],'allowed_mentions':{'parse':[]}}).encode()
    request=urllib.request.Request(url,data=msg,headers={'Content-Type':'application/json'},method='POST')
    for n in range(3):
        try:
            with urllib.request.build_opener(dc._NoRedirect()).open(request,timeout=5):return True
        except urllib.error.HTTPError as error:
            if error.code!=429 and error.code<500:raise
            delay=retry_delay(error,n)
        except OSError:delay=2**n
        if n==2 or delay>60:break
        time.sleep(delay)
    raise OSError('Falha no envio')

