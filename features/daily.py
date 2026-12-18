from datetime import datetime,timedelta
from collections import Counter
from .privacy import mask

def period(name):
    now=datetime.now()
    start=now.replace(hour=0,minute=0,second=0,microsecond=0)
    if name=='ontem':return (start-timedelta(days=1)).timestamp(),start.timestamp()
    days={'7 dias':7,'30 dias':30}.get(name,1)
    return (start-timedelta(days=days-1)).timestamp(),now.timestamp()

def summary(rows,hidden=True):
    if not rows:return ''
    causes=Counter()
    for r in rows:causes.update(r['causas'])
    top=sorted(rows,key=lambda r:-r['quedas'])[:3]
    return '\n'.join([f"Contas com tempo online: {sum(r['online']>0 for r in rows)}",
        "Tempo online: %.2f h"%(sum(r['online'] for r in rows)/3600),
        "Reconexões: "+str(sum(r['reconexoes'] for r in rows)),
        'Causas: '+(', '.join(f'{k} ({n})' for k,n in causes.most_common(4)) or '—'),
        'Mais quedas: '+(', '.join(f"{mask(r['id'],'id') if hidden else r['id']} ({r['quedas']})" for r in top if r['quedas']) or '—')])

