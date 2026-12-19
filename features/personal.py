"""Desktop shortcuts shared by the two native views."""
import ctypes
from ctypes import wintypes
import threading
from .storage import write

LOCAL={
 'add':('Adicionar conta','Ctrl+N'),'find':('Pesquisar','Ctrl+F'),
 'play':('Entrar no jogo','Ctrl+Enter'),'retry':('Reconectar seleção','Ctrl+R'),
 'config':('Configurações','Ctrl+,'),'palette':('Comandos','Ctrl+K'),
 'refresh':('Atualizar','F5'),'hide':('Privacidade','Ctrl+Shift+P'),
 'mini':('Mini janela','Ctrl+M'),'panel':('Painel','Ctrl+B'),
 'undo':('Desfazer','Ctrl+Z'),'redo':('Refazer','Ctrl+Y'),
 'layout':('Organizar janelas','Ctrl+Shift+W'),
 'select':('Selecionar todas','Ctrl+A'),'copy':('Copiar nome','Ctrl+C'),
 'delete':('Remover seleção','Delete')}
GLOBAL={'all':('Reconectar todas','Ctrl+Alt+R'),'hold':('Pausar ou retomar reconexões','Ctrl+Alt+S'),
        'small':('Mini janela','Ctrl+Alt+M'),'private':('Privacidade','Ctrl+Alt+P')}
COMMANDS={**LOCAL,**GLOBAL}
DEFAULT={k:v for k,(_,v) in COMMANDS.items()}
MOD={'CTRL':2,'SHIFT':4,'ALT':1}
VK={**{chr(i):i for i in [*range(65,91),*range(48,58)]},**{f'F{i}':111+i for i in range(1,13)},
    'ENTER':13,'DELETE':46,',':188}


def parse(combo):
    *mods,key=[s.strip().upper() for s in combo.split('+')]
    if key not in VK or len(set(mods))!=len(mods) or not set(mods)<=MOD.keys():raise ValueError()
    mask=sum(MOD[m] for m in mods)
    if not mask&3 and not (112<=VK[key]<=123 or key=='DELETE'):raise ValueError()
    if (mask,key) in [(1,'F4'),(1,'TAB'),(3,'DELETE')]:raise ValueError()
    symbol={'ENTER':'Return','DELETE':'Delete',',':'comma'}.get(key,key.lower() if len(key)==1 and not mask&4 else key)
    seq='-'.join([name for bit,name in [(2,'Control'),(4,'Shift'),(1,'Alt')] if mask&bit]+[symbol])
    return mask,VK[key],'<'+seq+'>'


def validate(keys):
    seen={}
    for k in COMMANDS:
        pair=parse(keys[k])[:2]
        if k in GLOBAL and not pair[0]&3:raise ValueError()
        if pair in seen:raise ValueError('Conflito entre '+COMMANDS[seen[pair]][0]+' e '+COMMANDS[k][0])
        seen[pair]=k


def listen(keys,stop,post,api=None):
    api=api or ctypes.windll.user32
    active={}
    try:
        for i,k in enumerate(GLOBAL,1200):
            mask,vk,_=parse(keys[k])
            if api.RegisterHotKey(None,i,mask|0x4000,vk):active[i]=k
            else:post(None,keys[k])
        msg=wintypes.MSG()
        while not stop.wait(.06):
            while api.PeekMessageW(ctypes.byref(msg),None,0x312,0x312,1):
                if msg.wParam in active:post(active[msg.wParam],None)
    finally:
        for i in active:api.UnregisterHotKey(None,i)


class Personal:
    def __init__(self,h):
        self.h=h
        ui=h.ui
        self.path=h.engine.root/'personal-v1.json'
        self.data=h.engine.personal
        self.stop=threading.Event()
        self.worker=None
        self.scripts={}
        from .automatic import Automatic
        self.auto=Automatic(self)
        for k in LOCAL:
            seq=parse(DEFAULT[k])[2]
            for w in (h.root,ui.table,ui.deck.cards):
                script=w.bind(seq)
                if script:self.scripts[w,k]=script
        self.conflicts=[]
        self.menus=[]
        for parent in (0,1):
            menu=h.root.nametowidget(ui.menubar.entrycget(parent,'menu'))
            for i in range((menu.index('end') or 0)+1):
                if menu.type(i)!='command':continue
                acc=menu.entrycget(i,'accelerator')
                k={v:k for k,v in DEFAULT.items()}.get(acc,'delete' if acc=='Del' else '')
                if k:self.menus.append((menu,i,k))
        self.keys=DEFAULT.copy()
        try:
            keys={**DEFAULT,**self.data.get('keys',{})}
            validate(keys)
        except (ValueError,TypeError,AttributeError):keys=DEFAULT.copy()
        self.bind(keys)
        h.root.bind('<Destroy>',lambda e:self.stop.set() if e.widget is h.root else None,add='+')
        import data_home,ui_text
        h.button(ui.general_page,"Idioma",lambda:ui_text.settings(h)).pack(anchor="w",padx=16,pady=4)
        h.button(ui.general_page,'Pasta de dados',lambda:data_home.settings(h)).pack(anchor='w',padx=16,pady=4)
        if data_home.warning:h.root.after(1200,lambda:h.notice(data_home.warning))
        h.button(ui.general_page,'Atalhos de teclado',self.shortcuts).pack(anchor='w',padx=16,pady=4)

    def save(self,**options):
        self.data.update(options)
        snapshot=self.data.copy()
        self.h.work(lambda:write(self.path,snapshot))

    def attach(self,canvas):
        for key in ('select','copy','delete'):
            script=self.scripts.get((self.h.ui.table,key))
            if script:
                self.scripts[canvas,key]=script
                canvas.bind(parse(self.keys[key])[2],script)

    def bind(self,keys):
        self.conflicts.clear()
        for menu,i,k in self.menus:menu.entryconfigure(i,accelerator=keys[k])
        for w,key in self.scripts:w.unbind(parse(self.keys[key])[2])
        for (w,k),script in self.scripts.items():w.bind(parse(keys[k])[2],script)
        self.keys=keys
        if getattr(self.h,'personal',None):self.h.modes.refresh()
        self.stop.set()
        previous=self.worker
        stop=self.stop=threading.Event()
        def post(key,error):
            self.h.results.put((self.action,(key,error,stop)))
        def run():
            if previous:previous.join()
            if not stop.is_set():listen(keys,stop,post)
        if self.data.get('global') is True:
            self.worker=threading.Thread(target=run,daemon=True)
            self.worker.start()

    def report(self,message):
        self.h.notice(message)
        self.h.ui.status_message=message
        if getattr(self.h.ui,'dashboard',None):self.h.ui.dashboard.schedule()

    def action(self,key,error,stop):
        h=self.h
        if stop.is_set() or h.locked:return
        if error:
            self.conflicts.append(error)
            self.report('Atalho indisponível no Windows · '+error)
            return
        if key=='hold':
            c=h.engine.connection
            c.suspended=not c.suspended
            self.report('Reconexões automáticas pausadas' if c.suspended else 'Reconexões automáticas retomadas')
        elif key=='all':
            ids=[row['userId'] for row in h.ui.state.get('accounts',[])]
            if ids and h.confirm('Reconectar todas',f'Reconectar {len(ids)} contas agora?'):
                h.ui.action('/reconnect',ids)
        elif key=='small' and h.on('mini'):
            from .mini import show
            show(h)
        elif key=='private' and h.on('privacy'):h.hide()
        else:h.notice('Ative o recurso nas configurações.')

    def shortcuts(self):
        h=self.h
        if h.locked:return
        fields=[('global','Atalhos globais do Windows',bool(self.data.get('global')))]
        fields.extend((k,('Global · ' if k in GLOBAL else '')+COMMANDS[k][0],self.keys[k]) for k in COMMANDS)
        def apply(d):
            if h.locked:return False
            keys={k:d[k].strip() for k in COMMANDS}
            try:validate(keys)
            except ValueError as exc:
                warning.config(text=str(exc) or 'Use Ctrl ou Alt com uma letra, número, Enter ou F1–F12.')
                return False
            self.save(keys=keys,**{'global':d['global']})
            self.bind(keys)
        body=h.form('Atalhos de teclado',fields,apply)
        warning=h.label(body,('Indisponíveis no Windows · '+', '.join(self.conflicts)) if self.conflicts else '')
        warning.pack(fill='x')
        def restore():
            apply(dict(DEFAULT,**{'global':False}))
            body.winfo_toplevel().destroy()
        h.button(body,'Restaurar padrão',restore).pack(anchor='w')
        return body
