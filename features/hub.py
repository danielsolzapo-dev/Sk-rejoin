"""Tk thread coordinator for optional features."""
import queue
from ui_text import display
import time
import threading
import random
import tkinter as tk
from tkinter import ttk, simpledialog, filedialog, colorchooser
from datetime import datetime
from copy import deepcopy

from . import NAMES, REQUIRES, privacy, panel, mini, dialogs, notifications, alerts, logs
from .media import Media
from .undo import History
from .storage import write
from .organizer import Organizer
from .monitor import Monitor
from .security import Security

class Hub(Security, Organizer, Monitor):
    def __init__(self,ui,engine):
        self.ui=ui
        self.root=ui.root
        self.engine=engine
        self.store=engine.store
        self.data=self.store.data
        self.options=self.store.options
        self.on=self.store.on
        self.results=queue.Queue()
        self.engine.alert=lambda *args:self.results.put((self.event,args))
        self.history=History()
        self.media=Media(self)
        def scrolled(first,last):
            ui.deck.scroll.set(first,last)
            if self.on('avatars') or self.on('games'):self.media.request()
        ui.deck.cards.configure(yscrollcommand=scrolled)
        original=ui.table.cget('yscrollcommand')
        def table_scroll(first,last):
            if original:ui.root.tk.call(original,first,last)
            if ui.deck.mode=='Compacto':
                self.media.compact_rows(self.media.viewport())
                self.media.request()
        ui.table.configure(yscrollcommand=table_scroll)
        self.locked=False
        self.last_input=time.monotonic()
        self.hidden_data=self.on('privacy') and self.options.get('hidden',False)
        if getattr(self.ui, 'preferences_view', None):
            self.ui.preferences_view.privacy(self.hidden_data)
        self.active_group='*'
        self.group_ids=[]
        self.alert_times={}
        self.floaters=[]
        self.jobs=[]
        self.previous={}
        self.loaded=False
        self.last_daily=''
        self.delivery='Sem envios'
        self.panel_width=int(ui.compact_panel.cget('width'))
        self.panel_timer=None
        self.resizing=None
        self.variables={}
        self.head=tk.Frame(ui.header_tools)
        self.head.pack(side='left')
        self.top_buttons={}
        for k,title,action in [('privacy','◉',self.hide),('mini','Mini',lambda:mini.show(self)),
                            ('panel','« »',lambda:panel.toggle(self)),('notifications','♢ 0',self.inbox),
                            ('stats','Estatísticas',self.statistics)]:
            self.top_buttons[k]=self.button(self.head,title,action)
        self.tools=tk.Menubutton(self.head,text=display('Recursos')+' ▾',relief='flat',cursor='hand2')
        self.menu=tk.Menu(self.tools,tearoff=False)
        utilities=self.root.nametowidget(ui.menubar.entrycget(1,'menu'))
        self.submenu=tk.Menu(utilities,tearoff=False)
        utilities.add_cascade(label=display('Recursos'),menu=self.submenu)
        self.tools.config(menu=self.menu)
        self.tools.pack(side='right')
        self.groupbar=tk.Frame(ui.filters_frame.master)
        self.quick=tk.Frame(ui.compact_panel)
        self.quick.grid(row=8,column=0,sticky='ew')
        self.health=self.label(self.quick,'')
        self.footer=self.label(ui.footer_line,'')
        self.footer.grid(row=0,column=3)
        self.install_preferences()
        from .modes_ui import Controls
        self.modes=Controls(self)
        from .accounts_ui import AccountTools
        self.account_tools=AccountTools(self)
        from .connection_ui import ConnectionUI
        self.connection_ui=ConnectionUI(self)
        self.refresh_tools()
        for key,feature,fn in [('Control-Shift-P','privacy',self.hide),('Control-m','mini',lambda:mini.show(self)),
                         ('Control-b','panel',lambda:panel.toggle(self)),('Control-z','undo',lambda:self.move(False)),
                         ('Control-y','undo',lambda:self.move(True))]:
            self.root.bind('<'+key+'>',lambda e,k=feature,f=fn:self.shortcut(e,k,f),add='+')
        from .personal import Personal
        self.personal=Personal(self)
        for key in ('<KeyPress>','<ButtonPress>','<Motion>'):
            self.root.bind_all(key,self.activity,add='+')
        self.root.bind('<Map>',self.mapped,add='+')
        ui.compact_panel.master.bind('<Configure>',self.resize,add='+')
        self.root.after(100,self.drain)
        self.root.after(1000,self.tick)
        self.root.after(1200,self.timer)
        self.root.after(5000,self.sample)
        self.root.after(400,self.ready)

    def activity(self,e):
        self.last_input=time.monotonic()

    def mapped(self,event):
        if event.widget is self.root and self.require_pin():
            self.lock()

    def ready(self):
        if self.require_pin():self.lock()
        elif self.engine.pending:self.resume()
        if self.on('panel'):panel.toggle(self,True)
        self.track('Início')

    def shortcut(self,e,key,fn):
        if self.locked or not self.on(key):return
        if key=='undo' and isinstance(e.widget,(tk.Entry,ttk.Entry,tk.Text)):return
        fn()
        return 'break'

    def resize(self,event):
        if self.on('panel'):
            if self.resizing:self.root.after_cancel(self.resizing)
            self.resizing=self.root.after(100,lambda:panel.toggle(self,True))

    def work(self,fn,done=None,pool=None,failed=None):
        def worker():
            try:
                value=fn()
                if done:self.results.put((done,(value,)))
            except Exception:
                self.results.put((failed or self.notice,('Operação indisponível. Confira os dados e tente novamente.',)))
        if not self.engine.closed:(pool or self.engine.io).submit(worker)

    def drain(self):
        for i in range(60):
            try:fn,args=self.results.get_nowait()
            except queue.Empty:break
            try:fn(*args)
            except tk.TclError:pass
            except Exception:self.notice('Não foi possível atualizar o recurso.')
        self.root.after(100,self.drain)

    def save(self):
        snapshot=deepcopy(self.data)
        self.work(lambda:write(self.store.path,snapshot))

    def notice(self,text):
        self.ui.notice.config(text=privacy.safe(text))

    def name(self,row):
        name=row.get('username','')
        return privacy.mask(name) if self.hidden_data else name

    def label(self,master,title):
        p=self.ui.palette
        return tk.Label(master,text=title,font=('Segoe UI',9),bg=p['surface'],fg=p['text'],anchor='w')

    def button(self,parent,title,command):
        p=self.ui.palette
        return tk.Button(parent,text=display(title),command=command,bg=p['button'],fg=p['text'],relief='flat',
                         cursor='hand2',activebackground=p['hover'],activeforeground=p['text'],padx=6,pady=4,font=('Segoe UI',9))

    def confirm(self,title,message):
        return dialogs.notify(self.ui,'askyesno',title,message,parent=self.root)

    def ask(self,title,label,initial='',secret=False):
        return simpledialog.askstring(title,label,initialvalue=str(initial),parent=self.root,show='•' if secret else '')

    def form(self,title,fields,done):
        body=self.ui.dialog(title)
        items={}
        for key,label,initial in fields:
            self.label(body,display(label)).pack(fill='x',pady=(6,1))
            if type(initial)==bool:
                control=tk.BooleanVar(body,initial)
                tk.Checkbutton(body,variable=control,bg=self.ui.palette['surface']).pack(anchor='w')
            elif type(initial)==list:
                control=ttk.Combobox(body,values=initial,state='readonly')
                control.current(0)
                control.pack(fill='x')
            else:
                control=self.ui.entry(body)
                control.insert(0,str(initial))
                control.pack(fill='x',ipady=3)
            items[key]=control
        status=self.label(body,'')
        status.pack(fill='x')
        def save():
            try:
                if done({k:v.get() for k,v in items.items()}) is not False:
                    body.winfo_toplevel().destroy()
            except (ValueError,KeyError,TypeError,OverflowError):
                status.config(text='Verifique os valores e os limites indicados.',fg=self.ui.palette['error'])
        self.button(body,'Salvar',save).pack(anchor='w',pady=10)
        return body

    def install_preferences(self):
        ui=self.ui
        for page,name,keys in [(ui.general_page,'Segurança e estabilidade',list(NAMES)[:5]),
                (ui.general_page,'Organização',list(NAMES)[5:11]),(ui.advanced_page,'Monitoramento e avisos',list(NAMES)[11:20]),
                (ui.appearance_page,'Imagens e interface',list(NAMES)[20:])]:
            from sk_settings.window import section, switch, DESCRIPTIONS
            box = section(ui, page, name, 'shield' if keys[0]=='internet' else 'sliders')
            if box is page:
                box=tk.LabelFrame(page,text=display(name),padx=8,pady=8)
                box.pack(fill='x',padx=12,pady=8)
            else:
                box = tk.Frame(box, bg=ui.palette['surface'])
                box.pack(fill='x')
                box.columnconfigure(0, weight=1)
            for i,key in enumerate(keys):
                var=self.variables[key]=tk.BooleanVar(box,self.on(key))
                check=switch(ui,box,display(NAMES[key]),var,lambda k=key:self.change(k),
                             DESCRIPTIONS.get(key,''),anchor='w')
                if getattr(ui,'preferences_view',None):
                    check.grid(row=i,column=0,sticky='ew')
                else:
                    check.grid(row=i//2,column=i%2,sticky='ew')
                if key=='resources' and not __import__('features.resources',fromlist=['psutil']).psutil:
                    check.grid_remove()
        self.button(box,'Limpar cache de avatares',self.media.clear).grid(row=len(keys) if getattr(ui,'preferences_view',None) else (len(keys)+1)//2,column=0,sticky='w',pady=5)
        self.settings_actions = {}
        if getattr(ui, 'preferences_view', None):
            for key, title, glyph, action, fn in (
                ('backup', 'Backup protegido', 'database', 'Exportar backup', self.export_backup),
                ('logs', 'Registros', 'file', 'Abrir pasta de logs', self.open_logs),
            ):
                area = section(ui, ui.advanced_page, title, glyph)
                button = self.button(area, action, fn)
                button.pack(anchor='w')
                hint = self.label(area, 'Ative o recurso correspondente para usar esta opção.')
                self.settings_actions[key] = button, hint
        from heartbeat.window import attach
        attach(self)
        self.button(ui.advanced_page,'Preferências de alertas e registros',self.options_form).pack(anchor='w',padx=16,pady=6)

    def change(self,key):
        enable=self.variables[key].get()
        if key=='privacy' and not enable and self.require_pin():
            self.variables[key].set(True)
            self.notice('Remova o PIN antes de desativar a proteção.')
            return
        if enable and not all(self.on(k) for k in REQUIRES.get(key,[])):
            required=', '.join(NAMES[k] for k in REQUIRES[key])
            if not self.confirm('Recursos necessários','Ativar também '+required+'?'):
                self.variables[key].set(False)
                return
        self.store.set(key,enable)
        for k,v in self.variables.items():v.set(self.on(k))
        if not self.on('privacy') and self.hidden_data:self.hide()
        if not self.on('groups'):self.active_group='*'
        if not self.on('undo'):self.history.clear()
        if key=='panel':panel.toggle(self,True)
        self.save()
        if key in ('logs','stats','internet','causes','reports','daily','outage'):self.work(self.engine.configure)
        self.engine.note(None,NAMES[key]+(' ativado' if enable else ' desativado'))
        self.refresh_tools()
        self.ui.filter_accounts()
        self.ui.deck.update()

    def refresh_tools(self):
        p=self.ui.palette
        for key, (button, hint) in getattr(self, 'settings_actions', {}).items():
            enabled = self.on(key) and not self.locked
            button.configure(state='normal' if enabled else 'disabled')
            if enabled:
                hint.pack_forget()
            else:
                hint.pack(anchor='w')
        self.modes.refresh()
        self.account_tools.refresh()
        self.head.config(bg=p['bg'])
        self.tools.config(bg=p['button'],fg=p['text'])
        self.menu.delete(0,'end')
        self.submenu.delete(0,'end')
        for k,b in self.top_buttons.items():
            b.pack_forget()
            if self.on(k):b.pack(side='left',padx=2)
        actions=[
            ('privacy','Configurar ou remover PIN',self.pin_setup),('privacy','Bloquear agora',self.lock),
            ('backup','Exportar backup',self.export_backup),('backup','Restaurar backup',self.import_backup),
            ('groups','Grupos',self.groups),('library','Biblioteca',self.library),('notes','Apelido e notas',self.notes),
            ('schedule','Agendador',self.scheduler),('mini','Mini janela',lambda:mini.show(self)),
            ('undo','Desfazer',lambda:self.move(False)),('undo','Refazer',lambda:self.move(True)),
            ('stats','Estatísticas',self.statistics),('resources','CPU e memória',self.performance),
            ('support','Pacote de suporte',self.support),('logs','Abrir pasta de logs',self.open_logs),
            ('logs','Limpar logs',self.clear_logs),('notifications','Central de notificações',self.inbox),
            ('alerts','Configurar Discord',self.discord_options),('daily','Resumo diário',self.daily_options)]
        for k,title,fn in actions:
            if self.on(k):
                for menu in (self.menu,self.submenu):menu.add_command(label=display(title),command=fn)
        for menu in (self.menu,self.submenu):menu.add_command(label=display('Conexão e fila'),command=self.connection_ui.show)
        for label,action in self.account_tools.commands():
            self.menu.add_command(label=label,command=action)
        self.submenu.add_command(label=display('Configurar recursos'),command=self.ui.show_config)
        self.menu.add_command(label=display('Configurar recursos'),command=self.ui.show_config)
        self.quick.config(bg=p['surface'])
        for w in self.quick.winfo_children():
            if w is not self.health:w.destroy()
        for k,title,fn in [('library','Salvar destino',self.add_place),('library','Biblioteca',self.library),('notes','✎',self.notes)]:
            if self.on(k):self.button(self.quick,title,fn).pack(side='left')
        self.group_bar()
        self.ui.deck.update()

    def track(self,title):
        if not self.on('undo') or getattr(self,'moving',False):return
        self.history.track(dict(extra={k:self.data[k] for k in ('groups','members','notes')},
          visual={k:self.ui.ui_prefs.get(k) for k in ('orderV1','favoritesV1','cardsV1','theme','customAccent','effectsEnabled','animationIntensity','viewV1')}),title)

    def move(self,redo):
        if not redo and self.ui.removal_timer:
            self.ui.undo_remove()
            return
        if self.modes.busy:return
        source=self.history.future if redo else self.history.previous
        if source and source[-1][0]=='@mode':
            _,old,new,_=source[-1]
            self.modes.apply(new if redo else old,'history',redo=redo)
            return
        change=self.history.move(redo)
        if not change:return
        title,state=change
        self.moving=True
        try:
            self.data.update(state['extra'])
            for k,v in state['visual'].items():
                if v is None:self.ui.ui_prefs.pop(k,None)
                else:self.ui.ui_prefs[k]=v
            for k,(w,d) in self.ui.visual_scales.items():w.set(self.ui.ui_prefs.get('cardsV1',{}).get(k,d))
            self.ui.apply_theme(self.ui.ui_prefs.get('theme','violet'))
            self.ui.persist_ui()
            self.save()
            self.refresh_tools()
            self.ui.filter_accounts()
            self.notice(('Refeito: ' if redo else 'Desfeito: ')+title)
        finally:self.moving=False

    def observed(self,rows):
        active=list(rows.values())
        self.loaded=True
        self.engine.rows=active
        if not any(self.on(k) for k in NAMES):return
        for k,r in rows.items():
            prior=self.previous.get(k)
            if prior:
                if r.get('errorCode') and r.get('errorCode')!=prior.get('errorCode'):
                    self.event('Erro','Erro de conexão',int(k))
                if prior.get('attempts') and prior.get('connected') is None and r.get('connected') is not None:
                    self.event('Reconexão OK','Conexão restabelecida',int(k))
                if r.get('attempts') and r.get('attempts')==r.get('maxAttempts') and r['attempts']!=prior.get('attempts'):
                    self.event('Falha de reconexão','Limite de tentativas atingido',int(k))
        self.previous=rows
        self.work(lambda:self.engine.observe(active))
        self.media.request()
        self.footer.config(text='Sem internet' if self.on('internet') and self.engine.link.offline else '')
        self.selected()
