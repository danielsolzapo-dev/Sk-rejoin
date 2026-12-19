"""Account organization controls. All Tk changes run on the main thread."""
from copy import deepcopy
from pathlib import Path
import re
import shlex
import time
import tkinter as tk
from tkinter import filedialog
from uuid import uuid4
from . import account_tools as tools,account_sheet as sheet,groups,notes
from .storage import write


class AccountTools:
    def __init__(self,h):
        self.h=h
        self.ui=h.ui
        self.cfg=h.engine.account_options
        self.path=Path(h.engine.root)/'account-tools.json'
        self.checks=tools.Checks(h,self.cfg,self.save,self.render)
        self.issues={}
        self.signature=None
        self.last_query=None
        self.details=None
        self.bar=tk.Frame(self.ui.filters_frame.master)
        self.chips=tk.Frame(self.ui.filters_frame.master)
        self.views=h.button(self.ui.deck.pills,'Visões ▾',self.view_menu)
        self.ui.search_field.bind('<KeyRelease>',self.suggest,add='+')
        self.ui.search_field.bind('<FocusOut>',lambda _:self.close_hint(),add='+')
        self.hint=None
        self.tab=self.ui.sidebar_nav['Contas']
        self.title=self.tab.cget('text')
        h.button(self.ui.general_page,'Contas · alertas, sessões e pesquisa',self.settings).pack(anchor='w',padx=12,pady=6)
        self.utilities=h.root.nametowidget(self.ui.menubar.entrycget(1,'menu'))
        for title,fn in self.commands():self.utilities.add_command(label=title,command=fn)
        self.h.root.after(1000,self.tick)

    def commands(self):
        return [('Precisa de atenção',self.open_issues),('Verificar sessões',self.check),
                ('Verificador de contas',self.audit),('Exportar e importar lista',self.sheet_dialog),
                ('Preferências das contas',self.settings)]

    def allowed(self):
        if self.h.locked or self.h.hidden_data:
            self.h.notice('Desative o Modo Privacidade para acessar esses dados.')
            return False
        return True

    def save(self,done=None):
        data=deepcopy(self.cfg)
        self.h.work(lambda:write(self.path,data),done)

    def tick(self):
        if self.h.engine.closed:return
        self.h.root.after(10000,self.tick)
        self.checks.schedule(self.ui.rows)
        self.render()

    def settings(self):
        c=self.cfg
        def apply(v):
            if not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d',v['clock']):raise ValueError()
            v['spacing']=int(v['spacing'])
            if not 5<=v['spacing']<=3600:raise ValueError()
            if v['clock']!=c['clock']:c['day']=''
            c.update(v)
            if not v['periodic'] and not v['startup']:self.checks.queue.clear()
            self.save()
            self.refresh()
            self.ui.filter_accounts()
        self.h.form('Preferências das contas',[
            ('attention','Mostrar fila de atenção',c['attention']),
            ('advanced','Pesquisa avançada e visões',c['advanced']),
            ('startup','Consultar sessões ao abrir',c['startup']),
            ('periodic','Consultar sessões diariamente',c['periodic']),
            ('clock','Horário local (HH:MM)',c['clock']),
            ('spacing','Intervalo entre contas (5 a 3600 segundos)',c['spacing'])],apply)

    def check(self):
        if not self.allowed():return
        if self.checks.running or self.checks.queue:return self.h.notice('Verificação em andamento.')
        if not self.ui.rows:return self.h.notice('Nenhuma conta cadastrada.')
        if self.h.confirm('Verificar sessões',f'Consultar o Roblox para as {len(self.ui.rows)} contas cadastradas neste computador?'):
            self.checks.begin(self.ui.rows)

    def observe(self,rows):
        now=time.time()
        dirty=False
        for key,row in rows.items():
            seen=self.cfg['seen']
            if key not in seen:
                seen[key]=now
                dirty=True
            if row.get('connected') is not None and seen[key]!=0:
                seen[key]=0
                dirty=True
            saved=self.cfg['sessions'].get(key)
            if saved and saved.get('saved')!=row.get('saved'):
                self.cfg['sessions'].pop(key,None)
                dirty=True
        if dirty:self.save()
        self.render()

    def refresh(self):
        self.signature=self.last_query=None
        p=self.ui.palette
        self.views.config(bg=p['button'],fg=p['text'],activebackground=p['hover'],activeforeground=p['text'])
        if self.cfg['advanced'] and not self.h.hidden_data:self.views.pack(side='right')
        else:self.views.pack_forget()
        self.query(self.ui.search.get().strip().casefold())
        self.render()

    def render(self):
        h=self.h
        now=time.time()
        hb=getattr(self.ui,'hb',None)
        invalid=getattr(hb,'invalid',set())
        issues={}
        if self.cfg['attention'] and not h.locked:
            for key,row in self.ui.rows.items():
                reason=tools.reason(row,invalid,self.cfg['sessions'].get(key))
                if reason and self.cfg['ignored'].get(key,0)<=now:issues[key]=reason
        signature=(tuple(issues.items()),h.hidden_data,tuple(h.name(self.ui.rows[k]) for k in issues))
        if self.signature==signature:return
        self.signature=signature
        self.issues=issues
        self.tab.config(text=self.title+(f' ({len(issues)})' if issues else ''))
        for child in self.bar.winfo_children():child.destroy()
        self.bar.pack_forget()
        if issues:
            self.bar.config(bg=self.ui.palette['surface'])
            self.bar.pack(before=self.ui.filters_frame,fill='x',pady=3)
            h.button(self.bar,f'Precisa de atenção · {len(issues)}',self.open_issues).pack(side='left',padx=3)
            self.issue_row(self.bar,next(iter(issues)))
        if self.details is not None and self.details.winfo_exists():
            self.fill_issues()

    def issue_row(self,parent,key):
        reason,action=self.issues[key]
        name=self.h.name(self.ui.rows[key])
        self.h.button(parent,'Ignorar 1 h',lambda:self.ignore(key)).pack(side='right')
        self.h.button(parent,action,lambda:self.resolve(key,action)).pack(side='right',padx=3)
        self.h.label(parent,f'{name} · {reason}').pack(side='left',fill='x',expand=True,padx=4)

    def ignore(self,key):
        self.cfg['ignored'][key]=time.time()+3600
        self.save()
        self.render()

    def open_issues(self):
        if self.h.locked:return
        if self.details is not None and self.details.winfo_exists():self.details.winfo_toplevel().destroy()
        self.details=self.ui.dialog('Precisa de atenção')
        self.fill_issues()

    def fill_issues(self):
        for child in self.details.winfo_children():child.destroy()
        if not self.issues:self.h.label(self.details,'Nenhum alerta ativo.').pack()
        for key in self.issues:
            row=tk.Frame(self.details,bg=self.ui.palette['surface'])
            row.pack(fill='x',pady=2)
            self.issue_row(row,key)

    def focus(self,key):
        if key not in self.ui.rows:return False
        self.view('')
        self.ui.table.selection_set(key)
        self.ui.table.see(key)
        self.ui.load_profile()
        return self.ui.table.selection()==(key,)

    def resolve(self,key,action):
        if key not in self.issues or self.h.locked:return
        if action=='Reautenticar':
            if self.allowed():self.ui.manual_dialog(self.ui.rows[key]['username'])
        elif action=='Reconectar':
            if self.h.confirm('Reconectar','Solicitar a reconexão desta conta?'):self.h.action(action,[int(key)])
        elif self.focus(key):self.ui.connection_details()

    def query(self,query):
        advanced=self.cfg['advanced'] and not self.h.hidden_data
        words,terms=tools.parse(query) if advanced else (query,[])
        if self.last_query!=(words,tuple(terms)):
            self.last_query=words,tuple(terms)
            self.chips.pack_forget()
            for w in self.chips.winfo_children():w.destroy()
            if terms:
                self.chips.config(bg=self.ui.palette['bg'])
                self.chips.pack(after=self.ui.filters_frame,fill='x')
                for i,term in enumerate(terms[:5]):
                    others=terms[:i]+terms[i+1:]
                    text=' '.join([words]+[shlex.quote(t) for t in others]).strip()
                    self.h.button(self.chips,term[:24]+' ×',lambda q=text:self.ui.search.set(q)).pack(side='left',padx=2)
                self.h.button(self.chips,'Salvar visão',self.save_view).pack(side='right')
                if any(t.startswith('ping>') for t in terms) and not any('ping' in r for r in self.ui.rows.values()):
                    self.h.notice('Sem medição de ping disponível.')
        return words,terms

    def close_hint(self):
        if self.hint is not None:self.hint.destroy()
        self.hint=None

    def suggest(self,event):
        self.close_hint()
        if event.keysym in ('Escape','Return') or self.h.hidden_data or not self.cfg['advanced']:return
        text=self.ui.search.get()
        prefix,_,part=text.rpartition(' ')
        if not part:return
        choices=list(tools.SUGGESTIONS)+['grupo:'+g['name'] for g in self.h.data['groups'].values()]
        matches=[v for v in choices if v.casefold().startswith(part.casefold()) and v!=part][:6]
        if not matches:return
        field=self.ui.search_field
        self.hint=tk.Frame(self.ui.root,bg=self.ui.palette['border'])
        self.hint.place(in_=field,x=0,rely=1,anchor='nw')
        def pick(value):
            self.ui.search.set((prefix+' '+shlex.quote(value)+' ').lstrip())
            self.close_hint()
            field.icursor('end')
        for value in matches:self.h.button(self.hint,value,lambda v=value:pick(v)).pack(fill='x')

    def view(self,text):
        if self.h.locked:return
        self.ui.deck.favorite_filter=False
        self.ui.deck.chooser.current(0)
        self.h.active_group='*'
        self.h.group_bar()
        self.ui.search.set(text)

    def save_view(self):
        if not self.allowed():return
        text=self.ui.search.get().strip()
        if not text:return self.h.notice('Digite uma pesquisa primeiro.')
        name=(self.h.ask('Salvar visão','Nome da visão') or '').strip()
        if not name:return
        name=name[:48]
        if name in self.cfg['views'] and not self.h.confirm('Visão','Substituir esta visão?'):return
        self.cfg['views'][name]=text
        self.save()

    def view_menu(self):
        if not self.allowed():return
        menu=tk.Menu(self.views,tearoff=False)
        menu.add_command(label='Salvar pesquisa atual',command=self.save_view)
        menu.add_command(label='Limpar filtros',command=lambda:self.view(''))
        def remove(name):
            self.cfg['views'].pop(name,None)
            self.save()
        delete=tk.Menu(menu,tearoff=False)
        for name,q in self.cfg['views'].items():
            menu.add_command(label=name,command=lambda v=q:self.view(v))
            delete.add_command(label=name,command=lambda n=name:remove(n))
        if self.cfg['views']:menu.add_cascade(label='Excluir visão',menu=delete)
        try:menu.tk_popup(self.views.winfo_rootx(),self.views.winfo_rooty()+self.views.winfo_height())
        finally:menu.destroy()


    def snapshot(self):
        return deepcopy({k:self.h.data[k] for k in ('notes','groups','members')})

    def commit(self,before,after,title):
        if not self.allowed():return
        if before!=self.snapshot():return self.h.notice('Os dados mudaram. Gere outra prévia.')
        if before==after:return self.h.notice('Nenhuma alteração.')
        self.h.track('Antes da edição')
        self.h.data.update(after)
        self.h.changed(title)
        self.revert=before,deepcopy(after)
        self.h.notice(title+' · Desfazer em Verificador de contas.')

    def undo(self):
        pair=getattr(self,'revert',None)
        if not pair or self.snapshot()!=pair[1]:return self.h.notice('Não há edição recente que possa ser revertida.')
        if self.h.confirm('Desfazer','Restaurar a organização anterior à última edição?'):
            self.commit(pair[1],pair[0],'Organização restaurada')
            self.revert=None

    def audit(self):
        if not self.allowed():return
        body=self.ui.dialog('Verificador de contas')
        self.h.button(body,'Desfazer última edição de organização',self.undo).pack(anchor='w')
        self.h.button(body,'Desfazer último destino',self.undo_destination).pack(anchor='w')
        findings=list(tools.audit(self.ui.rows,self.h.data,self.cfg['seen'],time.time()))
        if not findings:self.h.label(body,'Nenhuma pendência encontrada.').pack()
        for key,reasons in findings:
            name=self.h.name(self.ui.rows[key])
            self.h.label(body,name+'   ·   '+' / '.join(reasons)).pack(fill='x',pady=(10,2))
            bar=tk.Frame(body,bg=self.ui.palette['surface'])
            bar.pack(fill='x')
            self.h.button(bar,'Editar dados',lambda k=key:self.edit(k)).pack(side='left')
            self.h.button(bar,'Destino',lambda k=key:self.destination(k)).pack(side='left',padx=4)
            self.h.button(bar,'Perfil',lambda k=key:self.profile(k)).pack(side='left')
            if 'Nome duplicado' in reasons:
                self.h.button(bar,'Mesclar dados',lambda k=key:self.merge(k)).pack(side='left')
            self.h.button(bar,'Remover',lambda k=key:self.remove(k)).pack(side='right')

    def destination(self,key):
        if key not in self.ui.rows or not self.allowed():return
        row=self.ui.rows[key]
        if row.get('rejoin'):
            return self.h.notice('Reconexão ativa. Use Perfil para revisar o destino desta conta.')
        old=(row.get('profile') or {}).get('place')
        value=self.h.ask('Definir destino','Place ID',old or '')
        if not value:return
        if not re.fullmatch('[1-9][0-9]{0,15}',value):return self.h.notice('Place ID inválido.')
        if old!=int(value):self.set_destination(key,old,int(value))

    def undo_destination(self):
        prior=getattr(self,'last_destination',None)
        if not prior:return self.h.notice('Nenhum destino para desfazer.')
        self.set_destination(*prior)

    def set_destination(self,key,old,new):
        if key not in self.ui.rows or not self.allowed():return
        if not self.h.confirm('Alterar destino',f"{self.ui.rows[key]['username']} · {old or 'Sem destino'} → {new or 'Sem destino'}"):return
        def done(_):
            self.last_destination=(key,new,old)
            self.h.notice('Destino alterado. Você pode desfazer no verificador.')
            self.ui.refresh()
        self.h.work(lambda:tools.update_destination(self.h.engine.app,key,old,new),done,
                    failed=lambda _:self.h.notice('Aguarde a fila ou revise o perfil e a reconexão.'))

    def profile(self,key):
        if self.allowed() and self.focus(key):
            self.ui.toggle_controls()
            self.ui.profile_window.lift()

    def remove(self,key):
        row=self.ui.rows.get(key)
        if not row or not self.allowed():return
        if self.h.confirm('Remover conta',f"Remover {row['username']} do SK Rejoin?\nVocê terá 6 segundos para desfazer antes da exclusão local."):
            self.ui.schedule_remove([int(key)])

    def merge(self,key):
        if not self.allowed() or key not in self.ui.rows:return
        name=self.ui.rows[key]['username'].casefold()
        candidates=[k for k,r in self.ui.rows.items() if k!=key and r['username'].casefold()==name]
        if not candidates:return
        def execute(v):
            source=v['source']
            if source not in self.ui.rows or key not in self.ui.rows:return
            before=self.snapshot()
            after=deepcopy(before)
            old=after['notes'].get(key,{})
            other=after['notes'].get(source,{})
            targets=[]
            for field in ('alias','note','color'):
                if other.get(field) and not old.get(field):
                    old[field]=other[field]
                    targets.append(dict(alias='apelido',note='notas',color='etiqueta')[field])
            if old:after['notes'][key]=old
            if source in after['members'] and not after['members'].get(key):
                after['members'][key]=after['members'][source]
                targets.append('grupo')
            if not targets:return self.h.notice('Nada a preencher.')
            if self.h.confirm('Mesclar dados',f"De {source} para {key} · {', '.join(targets)}\nAs duas contas e suas sessões serão mantidas."):
                self.commit(before,after,'Dados mesclados')
        self.h.form('Preencher dados ausentes · '+key,[('source','ID da conta de origem',candidates)],execute)

    def edit(self,key):
        if not self.allowed() or key not in self.ui.rows:return
        before=self.snapshot()
        old=before['notes'].get(key,{})
        choices={'Sem grupo':''}
        for i,(gid,group) in enumerate(before['groups'].items()):
            choices[f"{i+1} · {group['name']}"]=gid
        selected=next((k for k,v in choices.items() if v==before['members'].get(key)), 'Sem grupo')
        def save(v):
            if key not in self.ui.rows:return
            after=deepcopy(before)
            groups.assign(after,choices[v['group']],[key])
            notes.save(after['notes'],key,v['alias'],v['note'],old.get('color',''))
            if self.h.confirm('Confirmar alterações',f"{self.ui.rows[key]['username']} · {v['alias']} · {v['group']}\nNotas · {v['note'][:120]}"):
                self.commit(before,after,'Dados atualizados')
            else:return False
        self.h.form('Organizar conta',[('alias','Apelido',old.get('alias','')),('note','Notas',old.get('note','')),
                     ('group','Grupo',[selected]+[k for k in choices if k!=selected])],save)

    def sheet_dialog(self):
        if not self.allowed():return
        body=self.ui.dialog('Lista de contas')
        self.h.label(body,'Exporta as contas filtradas. A referência serve para importar neste PC.').pack(anchor='w')
        self.h.label(body,'Revise apelidos, grupos e notas antes de compartilhar.').pack(anchor='w')
        hide=tk.BooleanVar(body,True)
        tk.Checkbutton(body,text='Ocultar usuários e IDs',variable=hide,bg=self.ui.palette['surface'],
                       fg=self.ui.palette['text'],selectcolor=self.ui.palette['button']).pack(anchor='w',pady=8)
        self.h.button(body,'Exportar CSV ou TXT',lambda:self.export(hide.get())).pack(anchor='w',pady=4)
        self.h.button(body,'Importar com prévia',self.import_file).pack(anchor='w')
        self.h.button(body,'Desfazer última edição de organização',self.undo).pack(anchor='w',pady=4)

    def export(self,hide):
        if not self.allowed():return
        rows={k:self.ui.rows[k] for k in self.ui.table.get_children() if k in self.ui.rows}
        if not rows:return self.h.notice('Nenhuma conta visível.')
        path=filedialog.asksaveasfilename(parent=self.h.root,defaultextension='.csv',filetypes=[('CSV','*.csv'),('Texto','*.txt')])
        if not path or not self.allowed():return
        if Path(path).suffix.lower() not in ('.csv','.txt'):return self.h.notice('Escolha CSV ou TXT.')
        data=self.snapshot()
        for key in rows:self.cfg['references'].setdefault(key,'R'+uuid4().hex)
        refs=self.cfg['references'].copy()
        def ready(_):
            if self.allowed():
                self.h.work(lambda:sheet.export(path,rows,data,refs,hide),lambda _:self.h.notice(f'{len(rows)} contas exportadas.'))
        self.save(ready)

    def import_file(self):
        if not self.allowed():return
        path=filedialog.askopenfilename(parent=self.h.root,filetypes=[('Lista SK','*.csv *.txt')])
        if not path or not self.allowed():return
        data=self.snapshot()
        keys=set(self.ui.rows)
        refs=self.cfg['references'].copy()
        def show(result):
            if not self.allowed():return
            after,changes=result
            if not changes:return self.h.notice('Nenhuma alteração na planilha.')
            body=self.ui.dialog('Prévia da importação')
            def apply():
                if not self.allowed() or set(self.ui.rows)!=keys:return self.h.notice('Contas alteradas. Refaça a prévia.')
                if self.h.confirm('Importar',f'Aplicar as alterações de {len(changes)} contas?'):
                    self.commit(data,after,'Lista importada')
                    body.winfo_toplevel().destroy()
            self.h.button(body,'Confirmar importação',apply).pack(anchor='w')
            for key,fields in changes:
                row=self.ui.rows.get(key,{})
                self.h.label(body,self.h.name(row)+' · '+', '.join(fields)).pack(anchor='w',pady=(8,1))
                for label,s in [('Antes',data),('Depois',after)]:
                    entry=s['notes'].get(key,{})
                    group=s['groups'].get(s['members'].get(key),{}).get('name','—')
                    line=self.h.label(body,f"{label} · {entry.get('alias','')} / {group} / {entry.get('note','')}")
                    line.config(wraplength=460,justify='left')
                    line.pack(fill='x')
        self.h.work(lambda:sheet.preview(path,keys,data,refs),show,
                    failed=lambda _:self.h.notice('Lista inválida ou referências desconhecidas. Nenhuma alteração.'))
