from uuid import uuid4

def save(data,name,color,key=None):
    if not name.strip() or (not key and len(data['groups'])>=50):raise ValueError()
    groups=data['groups']
    key=key or uuid4().hex
    row=groups.setdefault(key,dict(order=len(groups),collapsed=False))
    row.update(name=name.strip()[:50],color=color)
    return key

def assign(data,key,ids):
    if key and key not in data['groups']:raise ValueError()
    for uid in ids:
        if key:data['members'][str(uid)]=key
        else:data['members'].pop(str(uid),None)

def delete(data,key):
    assign(data,None,[k for k,v in data['members'].items() if v==key])
    data['groups'].pop(key,None)

