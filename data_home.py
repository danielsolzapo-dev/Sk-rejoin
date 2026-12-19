"""Select storage before opening SQLite, preferences or the account vault."""
import ctypes
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
from features.storage import atomic

LOCAL=Path(os.environ.get('LOCALAPPDATA',str(Path.home())))
BASE=Path(sys.executable if getattr(sys,'frozen',False) else __file__).resolve().parent
MARKER=BASE/'SK-Rejoin.portable'
POINTER=LOCAL/'sk-rejoin-home-v1.json'
warning=''


def digest(path):
    with path.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()


def inventory(root):
    result={}
    for base,dirs,files in os.walk(root,onerror=fail):
        for name in dirs+files:
            path=Path(base)/name
            if getattr(path.lstat(),'st_file_attributes',0)&1024 or path.is_symlink():
                raise ValueError('Não use links na pasta de dados.')
            if name in files and path!=root/'heartbeat.instance':
                if not path.is_file():raise ValueError()
                result[path.relative_to(root)]=digest(path)
    return result


def fail(error):
    raise error


def validate(source,dest):
    if not dest.is_absolute() or dest.name!='RejoinDesk' or dest.exists() or not dest.parent.is_dir():
        raise ValueError('Escolha uma pasta sem uma subpasta RejoinDesk existente.')
    if os.name=='nt' and ctypes.windll.kernel32.GetDriveTypeW(dest.anchor) not in (2,3):
        raise ValueError('Escolha uma unidade local.')
    if dest.resolve()!=dest or dest.is_relative_to(source.resolve()):raise ValueError('Destino inválido.')


def transfer(source,dest):
    validate(source,dest)
    before=inventory(source)
    with tempfile.TemporaryDirectory(dir=dest.parent,prefix='.sk-stage-') as temp:
        stage=Path(temp)/'RejoinDesk'
        stage.mkdir()
        for rel in before:
            (stage/rel).parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(source/rel,stage/rel)
        if before!=inventory(stage) or before!=inventory(source):raise OSError('Falha de verificação')
        stage.rename(dest)


def store(**fields):
    atomic(POINTER,json.dumps(dict(schema_version=1,**fields)).encode())


def schedule(source,parent):
    if MARKER.is_file():raise ValueError('Remova o marcador portátil antes de migrar.')
    dest=Path(parent)/'RejoinDesk'
    validate(source,dest)
    store(root=str(source),pending=str(dest))


def resolve():
    global warning
    if MARKER.is_file():return BASE/'RejoinDesk'
    if not POINTER.exists():return LOCAL/'RejoinDesk'
    data=json.loads(POINTER.read_bytes())
    source=Path(data['root'])
    if data.get('schema_version')!=1 or not source.is_absolute() or not source.is_dir() or source.name!='RejoinDesk':
        raise OSError('Pasta de dados indisponível. Reconecte a unidade e tente de novo.')
    if data.get('pending'):
        from heartbeat.service import guard
        try:
            with guard(source):
                dest=Path(data['pending'])
                transfer(source,dest)
                store(root=str(dest))
                return dest
        except (OSError,ValueError):
            warning='Falha ao mover os dados. A pasta original foi mantida.'
            try:store(root=str(source))
            except OSError:pass
    return source


def settings(h):
    from tkinter import filedialog
    from ui_text import display
    if h.locked:return
    source=h.engine.root
    body=h.ui.dialog('Pasta de dados')
    def label(value):
        w=h.label(body,display(value))
        w.configure(wraplength=475,justify='left')
        w.pack(fill='x',pady=8)
        return w
    label('Modo portátil' if MARKER.is_file() else 'Pasta atual')
    if not h.hidden_data:label(str(source))
    status=label('Escolha uma pasta local privada. No próximo início o app verifica a cópia e guarda a origem como backup.')
    def move():
        folder=filedialog.askdirectory(parent=body.winfo_toplevel(),mustexist=True)
        if not folder or h.locked:return
        if not h.confirm('Pasta de dados','Copiar todos os dados, inclusive sessões protegidas, para RejoinDesk na pasta escolhida ao reiniciar?'):return
        def report(msg):
            if status.winfo_exists():status.configure(text=msg)
        h.work(lambda:schedule(source,folder),lambda _:report('Mudança agendada. Feche completamente e reabra o app.'),
               failed=lambda _:report('Escolha uma pasta local sem uma subpasta RejoinDesk existente.'))
    if not MARKER.is_file():
        h.button(body,'Mover dados atuais',move).pack(anchor='w')
        def cancel():
            h.work(lambda:store(root=str(source)),lambda _:h.notice('Mudança de pasta cancelada.'))
        h.button(body,'Cancelar mudança agendada',cancel).pack(anchor='w',pady=4)
    label('Para usar o modo portátil, crie SK-Rejoin.portable ao lado do executável ou de app.py com o app fechado. O perfil será lido da subpasta RejoinDesk desse local. Remova o marcador para voltar.')
    return body
