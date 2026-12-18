from datetime import datetime,timedelta
from uuid import uuid4

ACTIONS=('Abrir','Reconectar','Fechar','Pausar','Retomar')
def make(name,action,days,at,ids,group,place,late,all_accounts=False):
    if not name or action not in ACTIONS or not days or not set(days)<=set(range(7)):raise ValueError()
    if datetime.strptime(at,'%H:%M').strftime('%H:%M')!=at:raise ValueError()
    if not ids and not group and not all_accounts:raise ValueError()
    if action in ('Abrir','Reconectar') and not 0<place<10**16:raise ValueError()
    return dict(name=name,action=action,days=days,at=at,ids=ids,group=group,place=place,
                late=late,all=all_accounts,active=True,last='',result='')

def due(task,now,opening=False):
    if not task['active']:return
    for delta in range(16 if opening and task['late'] else 1):
        d=now-timedelta(minutes=delta)
        stamp=d.strftime('%Y-%m-%d %H:%M')
        if d.weekday() in task['days'] and task['at']==stamp[-5:] and stamp>task['last']:
            return stamp

def targets(t,rows,members):
    return [int(i) for i in rows if t['all'] or (t['group'] and members.get(i)==t['group']) or int(i) in t['ids']]

def collide(a,b):
    return a['at']==b['at'] and bool(set(a['days']) & set(b['days'])) and (
        a['all'] or b['all'] or (a['group'] and a['group']==b['group']) or bool(set(a['ids']) & set(b['ids'])))

