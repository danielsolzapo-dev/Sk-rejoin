import platform
import zipfile
import json
from .privacy import safe,scrub

def build(store,rows,lines,version,diagnostic):
    # Only known event categories and sanitized messages, never raw files.
    doc={'app':version,'Windows':platform.release(),'Python':platform.python_version(),
         'recursos':{k:store.on(k) for k in store.data['features'] if k.isidentifier() and k in __import__('features').NAMES}}
    def clean(line):
        text=scrub(str(line),rows)
        for n,row in enumerate(rows):
            from .privacy import mask
            name=row.get('username')
            if name:text=text.replace(mask(name),'Perfil-%03d'%(n+1))
        return text
    return {'ambiente.json':json.dumps(doc,ensure_ascii=False,indent=2),
            'eventos.txt':'\n'.join(clean(s) for s in lines[-2000:]),
            'diagnostico.txt':'\n'.join(clean(s) for s in diagnostic)}

def save(path,files):
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
        for name,text in files.items():z.writestr(name,text)

