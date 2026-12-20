import time
import tkinter as tk
from tkinter import filedialog
from pathlib import Path
from copy import deepcopy
from . import privacy, backup, recovery
from .storage import atomic,write

class Security:
    def require_pin(self):
        return self.on('privacy') and bool(self.data['pin'].get('digest'))

    def pin_setup(self):
        def set_pin(allowed):
            if not allowed:return self.notice('PIN inválido ou temporariamente bloqueado.')
            value=self.ask('Bloqueio','PIN de 4 a 8 dígitos ou senha de 8+ caracteres. Vazio remove.',secret=True)
            if value is None:return
            if not value:
                self.data['pin']={}
                self.save()
                return
            if self.ask('Bloqueio','Repita para confirmar',secret=True)!=value:return self.notice('Os valores não coincidem.')
            minutes=self.ask('Inatividade','Minutos para bloquear • 0 desativa',self.options.get('idle',0))
            if not minutes or not minutes.isdecimal():return
            self.options['idle']=int(minutes)
            def ready(pin):
                self.data['pin']=pin
                self.save()
                self.notice('Proteção salva.')
            self.work(lambda:privacy.create(value),ready)
        if self.require_pin():
            value=self.ask('Bloqueio','PIN ou senha atual',secret=True)
            if value is not None:self.verify_pin(value,set_pin)
        else:set_pin(True)

    def verify_pin(self,value,done):
        pin=self.data['pin']
        def checked(result):
            self.save()
            done(result)
        self.work(lambda:privacy.verify(pin,value),checked)

    def lock(self):
        if self.locked:return
        if not self.require_pin():return self.pin_setup()
        self.locked=True
        self.root.configure(menu='')
        self.covered=[]
        for w in self.root.winfo_children():
            if isinstance(w,tk.Toplevel) and w.winfo_viewable():
                self.covered.append(w)
                w.withdraw()
        self.ui.workspace.pack_forget()
        p=self.ui.palette
        box=tk.Frame(self.root,bg=p['bg'])
        box.pack(fill='both',expand=True)
        center=tk.Frame(box,padx=36,pady=24,bg=p['surface'])
        center.place(relx=.5,rely=.5,anchor='center')
        self.label(center,'SK Rejoin • Bloqueado').pack(pady=12)
        field=self.ui.entry(center)
        field.config(show='•')
        field.pack()
        status=self.label(center,'')
        status.pack(pady=8)
        def unlock(ok):
            button.config(state='normal')
            if not ok:
                seconds=max(0,int(self.data['pin'].get('until',0)-time.time())+1)
                status.config(text=f'Aguarde {seconds} s' if seconds else 'Código inválido')
                return
            self.locked=False
            self.root.configure(menu=self.ui.menubar)
            self.last_input=time.monotonic()
            box.destroy()
            self.ui.workspace.pack(fill='both',expand=True,padx=8,pady=8)
            for w in self.covered:
                if w.winfo_exists():w.deiconify()
            if self.engine.pending:self.resume()
        def submit(*_):
            if str(button.cget('state'))=='disabled':return
            v=field.get()
            field.delete(0,'end')
            button.config(state='disabled')
            self.verify_pin(v,unlock)
        button=self.button(center,'Desbloquear',submit)
        button.pack()
        field.bind('<Return>',submit)
        field.focus_set()

    def hide(self):
        self.hidden_data=not self.hidden_data if self.on('privacy') else False
        if getattr(self.ui, 'preferences_view', None):
            self.ui.preferences_view.privacy(self.hidden_data)
        self.options['hidden']=self.hidden_data
        self.account_tools.close_hint()
        if self.hidden_data:self.ui.search.set('')
        self.account_tools.refresh()
        self.save()
        self.ui.hide_tooltip()
        self.ui.place.config(show='•' if self.hidden_data else '')
        self.ui.row_cache={}
        self.ui._recent_cache=None
        self.top_buttons['privacy'].config(text='◉ Privado' if self.hidden_data else '◉')
        for w in self.root.winfo_children():
            if isinstance(w,tk.Toplevel) and w.winfo_viewable() and w is not self.ui.settings_window:
                w.withdraw()
        for key,r in self.ui.rows.items():
            self.ui.table.set(key,'account',self.name(r))
            self.ui.table.set(key,'server',self.identifier(r.get('jobId','')))
        self.ui.selected_summary.config(text='')
        self.ui.deck.update()
        self.selected()

    def identifier(self,value):
        return privacy.mask(value,'id') if self.hidden_data else value

    def text(self,s):
        return privacy.scrub(s,self.ui.rows.values()) if self.hidden_data else s

    def resume(self):
        snap=self.engine.pending
        if not snap or self.locked:return
        body=self.ui.dialog('Recuperação')
        w=body.winfo_toplevel()
        self.label(body,'O SK Rejoin foi encerrado inesperadamente. Retomar o monitoramento?').pack()
        self.label(body,', '.join(str(self.identifier(i)) for i in snap['active'])).pack()
        reopen=tk.BooleanVar(body,False)
        tk.Checkbutton(body,text='Também reabrir contas que estavam conectadas',variable=reopen,bg=self.ui.palette['surface'],fg=self.ui.palette['text']).pack()
        def finish(yes):
            self.engine.pending=None
            w.destroy()
            if yes:
                def restore():
                    with self.engine.app.LOCK:
                        self.engine.app.restore_profiles()
                        for uid in list(self.engine.app.REJOIN):
                            if uid not in snap['active']:self.engine.app.REJOIN.pop(uid)
                again=reopen.get()
                self.work(restore,lambda _ :self.action('Abrir',[i for i in snap.get('connected',[]) if i in snap['active']]) if again else None)
            self.engine.note(None,'Monitoramento retomado' if yes else 'Retomada recusada')
        self.button(body,'Retomar',lambda:finish(True)).pack(pady=5)
        self.button(body,'Ignorar',lambda:finish(False)).pack()
        w.protocol('WM_DELETE_WINDOW',lambda:finish(False))

    def backup_payload(self,visual):
        app=self.engine.app
        result={k:deepcopy(self.data[k]) for k in ('groups','members','notes','library')}
        result.update(ui=visual,profiles=app.accounts.read(app.PROFILES,{}),general=app.accounts.read(app.SETTINGS,{}))
        return backup.sanitize(result)

    def export_backup(self):
        fields=[('profiles','Perfis por ID',True),('org','Grupos, notas e destinos',False),('ui','Aparência, ordem e favoritos',True),('general','Ajustes gerais',True)]
        def export(v):
            path=filedialog.asksaveasfilename(parent=self.root,defaultextension='.skrbackup',filetypes=[('SK Rejoin','*.skrbackup')])
            if not path:return False
            pwd=self.ask('Backup','Senha de pelo menos 8 caracteres',secret=True)
            if not pwd or len(pwd)<8 or pwd!=self.ask('Backup','Confirme a senha',secret=True):raise ValueError()
            visual=deepcopy(self.ui.ui_prefs)
            def run():
                data=self.backup_payload(visual)
                backup.export(Path(path),pwd,{k:value for k,value in data.items() if v.get(k,v['org'])})
            self.work(run,lambda _:self.notice('Backup protegido salvo.'))
        self.form('Backup • sem sessões ou credenciais',fields,export)

    def import_backup(self):
        path=filedialog.askopenfilename(parent=self.root,filetypes=[('SK Rejoin','*.skrbackup')])
        if not path:return
        pwd=self.ask('Restaurar','Senha',secret=True)
        if not pwd:return
        def preview(incoming):
            ids=set(incoming.get('profiles',{}))
            existing=set(self.ui.rows)
            overlap=ids&existing
            conflicts=sum(any(self.ui.rows[k].get('profile',{}).get(field)!=v for field,v in incoming['profiles'][k].items()) for k in overlap)
            title=f'{len(ids-existing)} novos perfis, {len(overlap)} existentes, {conflicts} conflitos'
            def apply(choice):
                if not self.confirm('Restaurar backup','Restaurar os itens escolhidos? Perfis novos exigem login separado.'):return False
                visual=deepcopy(self.ui.ui_prefs)
                replace=choice['mode']=='Substituir'
                snapshot=deepcopy(self.data)
                def restore():
                    app=self.engine.app
                    with app.LOCK:
                        if app.BUSY:raise ValueError()
                        old=self.backup_payload(visual)
                        backup.export(self.engine.root/'antes-de-restaurar.skrbackup',pwd,old)
                        files=(app.SETTINGS,app.PROFILES,self.store.path,app.desktop_ui_path)
                        previous={f:f.read_bytes() if f.exists() else None for f in files}
                        settings=app.accounts.read(app.SETTINGS,{})
                        profiles=app.accounts.read(app.PROFILES,{})
                        for k,values in incoming.items():
                            if k=='general':settings.update(values)
                            elif k=='profiles':
                                for uid,v in values.items():
                                    profiles.setdefault(uid,{}).update(v)
                            elif k=='ui':visual.update(values)
                            elif replace:snapshot[k]=values
                            else:snapshot[k].update(values)
                        try:
                            if 'general' in incoming:app.accounts.write(app.SETTINGS,settings)
                            if 'profiles' in incoming:app.accounts.write(app.PROFILES,profiles)
                            write(self.store.path,snapshot)
                            if 'ui' in incoming:
                                import ui_preferences
                                ui_preferences.save(visual)
                        except Exception:
                            for f,raw in previous.items():
                                if raw is not None:atomic(f,raw)
                                else:f.unlink(missing_ok=True)
                            raise
                def done(_):
                    for key in ('groups','members','notes','library'):self.data[key]=snapshot[key]
                    self.ui.ui_prefs.update(visual)
                    self.ui.apply_theme(visual.get('theme','violet'))
                    self.history.clear()
                    self.refresh_tools()
                    self.notice('Itens restaurados. Reinicie para recarregar perfis.')
                self.work(restore,done)
            self.form(title,[('mode','Organização • perfis são mesclados por ID',['Mesclar','Substituir'])],apply)
        self.work(lambda:backup.read(Path(path),pwd),preview,failed=lambda _:self.notice('Não foi possível abrir o backup.'))
