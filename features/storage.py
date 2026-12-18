import json
import os
import tempfile
import threading
from pathlib import Path
from . import NAMES, REQUIRES

def atomic(path,data):
    path=Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
        tmp=Path(f.name)
        try:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        except Exception:
            f.close()
            tmp.unlink(missing_ok=True)
            raise
    try:
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)

def load(path):
    for f in (path,path.with_suffix(path.suffix+'.bak')):
        try:
            data=json.loads(f.read_text(encoding='utf8'))
            if isinstance(data,dict) and data.get('schema_version')==1:
                return data
        except (OSError,ValueError,RecursionError):
            pass
    return {}

def write(path,data):
    raw=json.dumps(dict(data,schema_version=1),ensure_ascii=False).encode()
    try:
        old=path.read_bytes()
        if json.loads(old).get('schema_version')==1:
            atomic(path.with_suffix(path.suffix+'.bak'),old)
    except (FileNotFoundError,ValueError,AttributeError):
        pass
    atomic(path,raw)

class Store:
    def __init__(self,root):
        self.root=Path(root)
        self.path=self.root/'features.json'
        self.data=load(self.path)
        self.lock=threading.RLock()
        for key in ('features','groups','members','notes','library','schedule','settings','pin'):
            if not isinstance(self.data.get(key),dict):
                self.data[key]={}
        for key in NAMES:
            if not isinstance(self.data['features'].get(key),dict):
                self.data['features'][key]={'enabled':key=='avatars'}
        self.options=self.data['settings']

    def on(self,key):
        return self.data['features'][key].get('enabled') is True and all(self.on(x) for x in REQUIRES.get(key,[]))

    def set(self,key,enabled):
        if enabled:
            for other in REQUIRES.get(key,[]):self.set(other,True)
        self.data['features'][key]['enabled']=bool(enabled)

    def save(self):
        with self.lock:
            write(self.path,self.data)
