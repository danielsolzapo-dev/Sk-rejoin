"""Global Roblox player preference. No client or profile files are modified."""
import codecs
import os
import re
import stat
import tempfile
import threading
import time
from pathlib import Path
from xml.parsers import expat
from .storage import load, write

NAME = re.compile(r'GlobalBasicSettings_([0-9]{1,12})\.xml', re.I)
CAP = 'FramerateCap'


def number(text):
    if not text:
        raise ValueError('Digite um valor')
    if not re.fullmatch('[0-9]{1,4}', str(text)) or not 1 <= int(text) <= 9999:
        raise ValueError('Informe um número inteiro de 1 a 9999.')
    return int(text)


def locate(folder):
    choices = []
    for path in folder.glob('GlobalBasicSettings_*.xml'):
        match = NAME.fullmatch(path.name)
        if match and path.is_file() and not path.is_symlink():
            choices.append((int(match[1]), path.stat().st_mtime_ns, path))
    if not choices:
        raise ValueError('Abra o Roblox uma vez para gerar o arquivo de configurações.')
    return max(choices)[2]


def document(raw):
    """Parse for structure only. Offset edits are applied to a lossless UTF-8 view."""
    invalid = 'XML inválido ou ambíguo. Nenhuma configuração foi alterada.'
    if not raw or len(raw) > 8*1024*1024:
        raise ValueError(invalid)
    encoding = 'utf-8'
    bom = b''
    for prefix, enc in ((codecs.BOM_UTF8,'utf-8'), (codecs.BOM_UTF16_LE,'utf-16-le'),
                        (codecs.BOM_UTF16_BE,'utf-16-be')):
        if raw.startswith(prefix):
            bom, encoding = prefix, enc
            break
    try:
        data = raw[len(bom):].decode(encoding).encode('utf-8')
    except UnicodeError:
        raise ValueError(invalid) from None
    parser = expat.ParserCreate('utf-8')
    stack, blocks, caps = [], [], []

    def reject(*args):
        raise ValueError(invalid)

    def start(tag, attrs):
        parent = stack[-1] if stack else None
        if attrs.get('name') == CAP and (tag != 'int' or not parent or parent[0] != 'Properties'):
            reject()
        stack.append((tag, attrs, parser.CurrentByteIndex, parent))

    def end(tag):
        node = stack.pop()
        _, attrs, pos, parent = node
        stop = parser.CurrentByteIndex
        if tag == 'Properties':
            if data.startswith(b'</Properties',stop):
                blocks.append((parent, pos, stop))
        if attrs.get('name') == CAP:
            m = re.fullmatch(rb'<int\s+name\s*=\s*["\']FramerateCap["\']\s*>\s*(-?[0-9]{1,12})\s*', data[pos:stop])
            if not m:reject()
            caps.append((pos+m.start(1),pos+m.end(1),m[1].decode()))

    parser.StartElementHandler = start
    parser.EndElementHandler = end
    parser.StartDoctypeDeclHandler = reject
    try:
        parser.Parse(data, True)
    except expat.ExpatError:
        raise ValueError(invalid) from None
    if len(caps) > 1:
        raise ValueError('FramerateCap duplicado. Arquivo preservado.')
    if caps:
        left,right,original = caps[0]
        def change(value):
            if value is None:
                # Remove only a property inserted by this feature.
                line = data.rfind(b'\n',0,left)+1
                opening = data.rfind(b'<int',0,left)
                closing = data.index(b'</int>',right)+6
                if not data[line:opening].strip() and data[closing:].startswith((b'\n',b'\r\n')):
                    return data[:line]+data[data.index(b'\n',closing)+1:]
                return data[:opening]+data[closing:]
            return data[:left]+str(value).encode()+data[right:]
    else:
        original = None
        preferred = [b for b in blocks if b[0] and b[0][1].get('class') in ('UserGameSettings','GameSettings')]
        candidates = preferred or blocks
        if len(candidates) != 1:reject()
        _,pos,stop = candidates[0]
        line = data.rfind(b'\n',pos,stop)+1
        multiline = bool(line and not data[line:stop].strip())
        indent = re.search(rb'\n([ \t]*)<\w',data[pos:stop])
        pad = (indent[1] if indent else data[line:stop]+b'\t') if multiline else b''
        newline = (b'\r\n' if b'\r\n' in data[pos:stop] else b'\n') if multiline else b''
        where = line if multiline else stop
        def change(value):
            if value is None:return data
            prop = b'<int name="FramerateCap">'+str(value).encode()+b'</int>'
            return data[:where]+pad+prop+newline+data[where:]

    def render(value):
        return bom+change(value).decode('utf-8').encode(encoding)
    return original,render


def backup_path(path):
    return path.with_name(path.name+'.skrejoin.bak')


def replace_checked(path, before, after):
    """Never roll back over an unrelated concurrent writer."""
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
        tmp = Path(f.name)
    try:
        with tmp.open('wb') as out:
            out.write(after)
            out.flush()
            os.fsync(out.fileno())
        if path.read_bytes() != before:
            raise OSError('Arquivo alterado durante a operação')
        os.replace(tmp,path)
    finally:
        tmp.unlink(missing_ok=True)


def commit_xml(path, raw, updated):
    if raw == updated:return
    if not path.stat().st_mode & stat.S_IWRITE:
        raise ValueError('Arquivo somente leitura. Libere a escrita e tente novamente.')
    backup = backup_path(path)
    if backup.is_symlink():raise ValueError('Cópia de segurança inválida.')
    if not backup.exists():
        try:
            with backup.open('xb') as out:
                out.write(raw)
                out.flush()
                os.fsync(out.fileno())
        except FileExistsError:
            pass
        except OSError:
            backup.unlink(missing_ok=True)
            raise
    document(backup.read_bytes())
    replace_checked(path,raw,updated)
    try:
        if path.read_bytes()!=updated:
            raise ValueError('O Roblox modificou o arquivo. Tente novamente.')
    except (ValueError,OSError):
        if path.read_bytes()==updated:
            replace_checked(path,updated,raw)
        raise


class Limiter:
    def __init__(self, root, folder, event):
        self.path = Path(root)/'global-fps.json'
        self.folder = Path(folder)
        self.event = event
        self.lock = threading.Lock()
        self.data = load(self.path)
        if not isinstance(self.data.get('originals'),dict):
            self.data['originals'] = {}
        if type(self.data.get('value')) is not int or not 1<=self.data['value']<=9999:
            self.data.update(enabled=False,value=None)
        self.data['enabled'] = self.data.get('enabled') is True

    def ceiling(self, profile):
        state = self.data
        if state['enabled'] and type(profile) is int:
            return min(profile,state['value'])
        return profile

    def report(self, text):
        try:self.event(text)
        except (RuntimeError,ValueError,OSError):pass

    def save(self, **changes):
        state = {**self.data,**changes}
        write(self.path,state)
        self.data = state

    def status(self):
        with self.lock:
            result=dict(enabled=self.data['enabled'],value=self.data['value'],path='',current=None,original=None)
            try:
                path=locate(self.folder)
                result['path']=str(path)
                saved=self.data['originals'] or self.data.get('last_restored',{})
                if isinstance(saved,dict):result['original']=saved.get(path.name)
                result['current']=document(path.read_bytes())[0]
            except ValueError as exc:result['error']=str(exc)
            except OSError:result['error']='Não foi possível ler as configurações do Roblox.'
            return result

    def apply(self, text):
        value=number(text)
        with self.lock:
            active=self.data['enabled']
            path=locate(self.folder)
            before=self.data.copy()
            raw=self.retry(path.read_bytes)
            try:
                self.retry(lambda:self.set_file(path,value))
                try:
                    self.save(enabled=True,value=value)
                except OSError:
                    applied=document(raw)[1](value)
                    if path.read_bytes()==applied:
                        replace_checked(path,applied,raw)
                    raise
            except (ValueError,OSError):
                if self.data!=before:
                    self.save(originals=before['originals'])
                raise
            self.report(('Limite global alterado' if active else 'Limite global ativado')+f' · {value} FPS')

    def set_file(self,path,value):
        raw=path.read_bytes()
        current,render=document(raw)
        changed=current is None or int(current)!=value
        if path.name not in self.data['originals']:
            self.save(originals={**self.data['originals'],path.name:current})
        if changed:
            updated=render(value)
            if document(updated)[0]!=str(value):raise ValueError('Falha ao validar o limite.')
            commit_xml(path,raw,updated)
        return changed

    def restore(self):
        with self.lock:
            originals=self.data['originals']
            if not originals:
                path=locate(self.folder)
                if not self.data['enabled'] and self.data.get('last_restored'):
                    raise ValueError('O valor original já foi restaurado.')
                backup=backup_path(path)
                if not backup.is_file() or backup.is_symlink():raise ValueError('Não há valor original guardado.')
                originals={path.name:document(backup.read_bytes())[0]}
            restored=0
            for name,original in originals.items():
                if not NAME.fullmatch(name) or (original is not None and not re.fullmatch('-?[0-9]{1,12}',str(original))):
                    raise ValueError('Valor original inválido.')
                path=self.folder/name
                if path.is_symlink():raise ValueError('Caminho de configuração inválido.')
                if not path.exists():continue
                def restore_file():
                    raw=path.read_bytes()
                    updated=document(raw)[1](original)
                    if document(updated)[0]!=original:raise ValueError('Falha ao validar a restauração.')
                    commit_xml(path,raw,updated)
                self.retry(restore_file)
                restored+=1
            if not restored:raise ValueError('Arquivo original não encontrado. Abra o Roblox uma vez para gerar as configurações.')
            self.save(enabled=False,originals={},last_restored=originals)
            self.report('Limite global desativado · valor original restaurado')

    def retry(self, action, attempts=3):
        for i in range(attempts):
            try:return action()
            except OSError:
                if i+1==attempts:
                    raise ValueError('Arquivo bloqueado ou sem permissão de escrita. Tente novamente.') from None
                time.sleep(.025*(i+1))

    def before_open(self):
        try:
            if not self.lock.acquire(timeout=.08):
                raise ValueError('Alteração em andamento.')
            try:
                if not self.data['enabled']:return
                changed=self.retry(lambda:self.set_file(locate(self.folder),self.data['value']),2)
            finally:self.lock.release()
            if changed:self.report('Limite global reaplicado antes da abertura')
        except Exception:
            self.report('Falha ao reaplicar limite global. A abertura continuará.')
