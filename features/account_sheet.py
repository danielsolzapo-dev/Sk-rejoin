"""Allowlisted CSV/TSV interchange. References are local random labels."""
from copy import deepcopy
import csv
from io import StringIO
from pathlib import Path
import re
from uuid import uuid4
from . import notes,groups,privacy
from .account_tools import state,place
from .storage import atomic

FIELDS=('Referência','Usuário','Apelido','Grupo','Place ID','Notas','Status','Online (s)')
PRIVATE='[omitido]'
SECRET=re.compile(r'(?i)cookie|token|webhook|password|senha|authorization|bearer|roblosecurity|session|sessão|ticket|https?://|[a-z0-9_+=/-]{28,}')


def protect(value,hidden=()):
    value=str(value or '')
    if SECRET.search(value) or privacy.safe(value)!=value or (hidden and re.search(r'\d{5,}',value)) or any(s and s in value.casefold() for s in hidden):
        return PRIVATE
    if value.lstrip().startswith(('=','+','-','@')) or value.startswith(("'",'\t','\r','\n')):
        return "'"+value
    return value


def encode(rows,data,refs,hide,delimiter):
    buf=StringIO(newline='')
    writer=csv.writer(buf,delimiter=delimiter)
    writer.writerow(FIELDS)
    hidden=tuple(v for key,row in rows.items() for v in (row['username'].casefold(),key,str(place(row) or ''))) if hide else ()
    for key,row in rows.items():
        note=data['notes'].get(key,{})
        group=data['groups'].get(data['members'].get(key),{})
        fields=[protect(v,hidden) for v in (note.get('alias'),group.get('name'),note.get('note'))]
        ref=refs.setdefault(key,'R'+uuid4().hex)
        destination=place(row)
        online=row.get('connected')
        writer.writerow((ref,'' if hide else protect(row['username']),fields[0],fields[1],
                         destination if not hide and type(destination)==int else '',
                         fields[2],state(row),int(online) if isinstance(online,(int,float)) else ''))
    return buf.getvalue().encode('utf-8-sig')


def delimiter(path):
    return ';' if Path(path).suffix.lower()=='.csv' else '\t'


def export(path,rows,data,refs,hide):
    atomic(Path(path),encode(rows,data,refs,hide,delimiter(path)))


def decode(value,old):
    if value==PRIVATE:return old
    if value.startswith("'"):value=value[1:]
    if SECRET.search(value) or '\x00' in value:raise ValueError()
    return value


def preview(path,keys,data,refs):
    with Path(path).open('rb') as f:raw=f.read(2_000_001)
    if len(raw)>2_000_000:raise ValueError()
    reader=csv.reader(StringIO(raw.decode('utf-8-sig'),newline=''),delimiter=delimiter(path),strict=True)
    if next(reader,None)!=list(FIELDS):raise ValueError()
    reverse={v:k for k,v in refs.items() if k in keys}
    seen=set()
    work=deepcopy(data)
    changes=[]
    for line in reader:
        if len(line)!=len(FIELDS) or line[0] not in reverse or line[0] in seen:raise ValueError()
        seen.add(line[0])
        key=reverse[line[0]]
        old=work['notes'].get(key,{})
        alias=decode(line[2],old.get('alias','')).strip()
        note=decode(line[5],old.get('note',''))
        current=work['members'].get(key)
        previous=work['groups'].get(current,{}).get('name','')
        name=decode(line[3],previous).strip()
        fields=[]
        if alias!=old.get('alias',''):fields.append('apelido')
        if note!=old.get('note',''):fields.append('notas')
        if fields:notes.save(work['notes'],key,alias,note,old.get('color',''))
        if name!=previous:
            if len(name)>50:raise ValueError()
            choices=[k for k,v in work['groups'].items() if v['name'].casefold()==name.casefold()]
            if len(choices)>1:raise ValueError()
            dest=choices[0] if choices else groups.save(work,name,'#8B5CF6') if name else None
            groups.assign(work,dest,[key])
            fields.append('grupo')
        if fields:changes.append((key,fields))
    return work,changes
