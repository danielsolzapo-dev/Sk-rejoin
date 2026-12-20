"""Tk controls for window layouts, presets, power rules and host usage."""
import time
import tkinter as tk
from . import window_layout as layout, notifications
from .presets import validate
from .system_monitor import Metrics, Rules


def first(value, choices):
    return [value]+[v for v in choices if v!=value]


def describe(state):
    mode=state['override']
    fps=state['fps'] or 'original'
    hb='Novo' if state['new'] else 'Clássico'
    details=(f"{mode['width']} × {mode['height']} px · reconexão {mode['delay']} s"
             if mode else 'Tamanho e reconexão dos perfis')
    return f"{mode.get('name','Personalizado')} · FPS {fps} · Heartbeat {hb}\n{details}"


class Controls:
    def __init__(self,h):
        self.h=h
        self.ui=h.ui
        self.model=h.engine.modes
        self.busy=self.sampling=self.configuring=False
        self.retry_at=0
        self.rules=Rules()
        self.metrics=Metrics()
        self.instances=None
        self.header=tk.Menubutton(h.ui.header_tools,text='Modos ▾',relief='flat',cursor='hand2')
        self.menu=tk.Menu(self.header,tearoff=False)
        self.header.config(menu=self.menu)
        self.header.pack(side='right',padx=2)
        self.footer=h.button(self.ui.footer_line,'CPU —   RAM —',self.panel)
        self.footer.config(pady=0)
        self.monitor=tk.BooleanVar(h.root,self.model.data['monitor'])
        from sk_settings.window import section, switch
        box=section(self.ui,self.ui.advanced_page,'Janelas e economia','window')
        if box is self.ui.advanced_page:
            box=tk.LabelFrame(self.ui.advanced_page,text='Janelas e economia',padx=8,pady=8)
            box.pack(fill='x',padx=12,pady=8)
        for name,fn in [('Organizar janelas',self.organizer),('Editar modos',self.editor),('Economia automática',self.automation)]:
            h.button(box,name,fn).pack(anchor='w',pady=2)
        switch(self.ui,box,text='Monitor do sistema no rodapé',variable=self.monitor,
                       command=lambda:self.save(monitor=self.monitor.get())).pack(fill='x',anchor='w')
        h.root.bind('<Control-Shift-W>',self.organizer,add='+')
        h.root.after(1200,self.tick)

    def refresh(self):
        p=self.ui.palette
        for widget in (self.header,self.footer):
            widget.config(bg=p['button'],fg=p['text'],activebackground=p['hover'],activeforeground=p['text'])
        self.menu.delete(0,'end')
        data=self.model.data
        self.header.config(text='Modos ▾' if not data['override'] else data['override']['name'][:14]+' ▾')
        for name in data['presets']:
            self.menu.add_command(label=name,command=lambda n=name:self.preview(n))
        self.menu.add_separator()
        self.menu.add_command(label='Voltar ao anterior',command=self.previous,
                              state='normal' if data['previous'] or data['automatic'] else 'disabled')
        self.menu.add_command(label='Editar modos',command=self.editor)
        self.menu.add_command(label='Economia automática',command=self.automation)
        self.menu.add_command(label='Organizar janelas',accelerator=self.h.personal.keys['layout'] if hasattr(self.h,'personal') else 'Ctrl+Shift+W',command=self.organizer)
        self.monitor.set(data['monitor'])
        if data['monitor']:self.footer.grid(row=0,column=4,padx=4)
        else:self.footer.grid_remove()

    def save(self,after=None,**changes):
        if self.busy or self.configuring:
            self.refresh()
            self.h.notice('Aguarde a operação em andamento.')
            return False
        self.configuring=True
        def done(ok):
            self.configuring=False
            self.refresh()
            self.h.notice('Configuração salva.' if ok else 'Não foi possível salvar.')
            if ok and after:after()
        self.h.work(lambda:self.model.save(**changes) or True,done,failed=lambda _:done(False))
        return True

    def organizer(self,event=None):
        if self.h.locked:return
        def build(screens):
            if self.h.locked:return
            cfg=self.model.data['layout']
            names={'Monitor principal':''}
            for device,(rect,_,dpi,_) in screens.items():
                x,y,r,b=rect
                names[f'{device} · {r-x} × {b-y} · {round(dpi*100/96)}%']=device
            selected=next((k for k,v in names.items() if v==cfg['screen']),None)
            if not selected:
                selected='Monitor desconectado · selecione outro'
                names[selected]=cfg['screen']
            def save(values):
                values['screen']=names[values['screen']]
                if values['screen'] and values['screen'] not in screens:raise ValueError()
                return self.save(self.arrange,layout=validate('layout',values))
            body=self.h.form('Organizar janelas',[
                ('mode','Layout',first(cfg['mode'],layout.MODES)),
                ('screen','Monitor de destino',first(selected,names)),
                ('margin','Margem em pixels lógicos (0 a 200)',cfg['margin']),
                ('taskbar','Respeitar barra de tarefas',cfg['taskbar']),
                ('auto','Reaplicar ao abrir novas contas',cfg['auto'])],save)
            self.h.label(body,'Salvar aplica o layout às janelas identificadas pelo SK Rejoin.').pack(anchor='w')
            for name in (layout.MINIMIZE,layout.RESTORE):
                self.h.button(body,name,lambda n=name:self.arrange(n)).pack(anchor='w',pady=3)
        self.h.work(layout.monitors,build)
        return 'break'

    def arrange(self,mode=None):
        if self.h.locked:return
        self.h.work(lambda:self.model.organize(mode),lambda n:self.h.notice(f'Janelas com solicitação enviada · {n}'),
                    failed=lambda _:self.h.notice('Confira o monitor e as janelas disponíveis.'))

    def editor(self):
        if self.h.locked:return
        body=self.ui.dialog('Editar modos')
        for name in self.model.data['presets']:
            self.h.button(body,name,lambda n=name:self.edit(n)).pack(fill='x',pady=3)
        def create():
            name=(self.h.ask('Novo modo','Nome do modo') or '').strip()
            if name and len(name)<=32 and name not in self.model.data['presets']:self.edit(name)
            else:self.h.notice('Use um nome novo de até 32 caracteres.')
        self.h.button(body,'+ Novo modo',create).pack(anchor='w',pady=6)

    def edit(self,name):
        presets=self.model.data['presets']
        cfg=presets.get(name,presets['Equilibrado'])
        def save(values):
            values['new']=values['new']=='Novo'
            return self.save(presets={**self.model.data['presets'],name:validate('preset',values)})
        self.h.form('Editar modo · '+name,[
            ('fps','FPS global (1 a 9999)',cfg['fps']),('width','Largura (160 a 1920)',cfg['width']),
            ('height','Altura (120 a 1080)',cfg['height']),('delay','Reconexão em segundos (10 a 3600)',cfg['delay']),
            ('new','Heartbeat',first('Novo' if cfg['new'] else 'Clássico',['Clássico','Novo']))],save)

    def automation(self):
        cfg=self.model.data['rules']
        def save(values):
            rules=validate('rules',values)
            if any(rules[k] for k in ('battery','cpu','ram','schedule')):
                if not self.h.confirm('Economia automática','Ao atender a qualquer regra, aplicar automaticamente?\n\n'+
                        describe(self.model.target('Economia',True))+'\n\nO Heartbeat atual será mantido.'):return False
            def done():
                self.rules=Rules()
                self.retry_at=0
            return self.save(done,rules=rules)
        self.h.form('Economia automática',[
            ('battery','Na bateria',cfg['battery']),('cpu','CPU acima de % por 60 s (0 desliga)',cfg['cpu']),
            ('ram','RAM acima de % por 60 s (0 desliga)',cfg['ram']),('schedule','Por horário',cfg['schedule']),
            ('start','Início (HH:MM)',cfg['start']),('end','Fim (HH:MM)',cfg['end'])],save)

    def previous(self):
        data=self.model.data
        self.preview(None,data['automatic'] or data['previous'])

    def preview(self,name,target=None):
        if self.h.locked or self.busy:return
        if name:target=self.model.target(name)
        if not target:return
        before=self.model.current()
        if before==target and not self.model.data['automatic']:
            self.h.notice('Este modo já está aplicado.')
            return
        message='Atual\n'+describe(before)+'\n\nAplicar\n'+describe(target)+'\n\nO tamanho vale para novas aberturas. O FPS pode exigir reiniciar o jogo.'
        if self.model.data['automatic']:message+='\nCom regras ativas, Economia poderá voltar em 5 s.'
        if self.h.confirm('Aplicar modo',message) and not self.h.locked:self.apply(target,'manual',before)

    def apply(self,target,action,expected=None,redo=None):
        h=self.h
        section=getattr(self.ui,'global_fps',None)
        if self.busy or self.configuring or (section and section.busy):
            h.notice('Aguarde a alteração em andamento.')
            return
        self.busy=True
        def done(pair):
            self.busy=False
            self.refresh()
            if hasattr(self.ui,'hb_new'):self.ui.hb_new.set(self.model.current()['new'])
            if section:
                section.text.set(str(self.model.current()['fps'] or ''))
                section.run('read')
            if not pair:
                self.retry_at=time.monotonic()+60
                h.notice('Modo não aplicado. Confira o FPS global e as configurações do Roblox.')
                return
            if redo is not None:h.history.move(redo)
            elif action=='manual' and h.on('undo'):h.history.mode(*pair)
            msg={'enter':'Economia automática ativada','exit':'Economia automática encerrada'}.get(action,'Modo aplicado · '+target['override'].get('name','Personalizado'))
            h.engine.note(None,msg)
            h.notice(msg)
            if action in ('enter','exit'):
                if h.on('notifications'):h.event('Sistema',msg)
                else:
                    notifications.append(h.engine.notices,'Sistema',None,msg)
                    h.persist_notices()
        h.work(lambda:self.model.apply(target,action,expected),done,failed=lambda _:done(None))

    def panel(self):
        if self.h.locked:return
        body=self.ui.dialog('Uso por instância')
        if self.instances is not None and self.instances.winfo_exists():
            self.instances.winfo_toplevel().destroy()
        self.instances=self.h.label(body,'Medindo processos identificados…')
        self.instances.pack(fill='x')

    def tick(self):
        h=self.h
        h.root.after(5000,self.tick)
        if self.sampling or h.engine.closed:return
        data=self.model.data
        rules=data['rules']
        visible=h.root.winfo_viewable() and not h.locked
        details=visible and self.instances is not None and self.instances.winfo_exists() and self.instances.winfo_viewable()
        shown=visible and data['monitor']
        auto=any(rules[k] for k in ('battery','cpu','ram','schedule')) or bool(data['automatic'])
        if not (shown or auto or details):return
        self.sampling=True
        def collect():
            sample=self.metrics.system(shown) if shown or any(rules[k] for k in ('battery','cpu','ram')) else {}
            return sample,self.metrics.instances(h.engine) if details else {}
        def done(result):
            self.sampling=False
            if not result:return
            stats,rows=result
            if shown:
                parts=[f"{key} {stats.get(key.lower()) if stats.get(key.lower()) is not None else '—'}%" for key in ('CPU','RAM')]
                if 'disk' in stats:parts.append(f"Disco {stats['disk']}%")
                if 'temp' in stats:parts.append(f"{stats['temp']} °C")
                self.footer.config(text='   '.join(parts))
            if details and self.instances.winfo_exists():
                lines=[]
                for uid,(ram,cpu) in rows.items():
                    account=self.ui.rows.get(str(uid),{})
                    name=h.name(account) if not h.hidden_data else 'Conta '+str(len(lines)+1)
                    lines.append(f"{name}    {ram:.0f} MB    "+('…' if cpu is None else f'{cpu:.1f}% CPU'))
                self.instances.config(text='\n'.join(lines) or 'Nenhuma instância identificada.')
            now=time.monotonic()
            if not auto or self.busy or self.configuring or data is not self.model.data:return
            active=self.rules.active(rules,stats,now,time.strftime('%H:%M'))
            if now<self.retry_at:return
            if active and not data['automatic']:self.apply(self.model.target('Economia',True),'enter')
            elif not active and data['automatic']:
                current=self.model.current()
                prior=dict(data['automatic'],new=current['new'])
                if current['fps']!=data['override'].get('fps'):
                    prior['fps']=current['fps']
                self.apply(prior,'exit')
        h.work(collect,done,failed=lambda _:done(None))
