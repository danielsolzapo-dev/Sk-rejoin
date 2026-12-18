import tkinter as tk
from tkinter import ttk
from datetime import datetime
from uuid import uuid4
import time
import re
from . import groups,notes,library,schedule,games

class Organizer:
    def changed(self,title):
        self.save()
        self.track(title)
        self.engine.note(None,title)
        self.group_bar()
        self.ui.filter_accounts()
        self.ui.deck.update()

    def group_bar(self):
        bar=self.groupbar
        for b in bar.winfo_children():b.destroy()
        bar.pack_forget()
        if not self.on('groups'):return
        bar.config(bg=self.ui.palette['bg'])
        bar.pack(after=self.ui.deck.pills,fill='x',pady=2)
        self.group_ids=['*','']+list(self.data['groups'])
        titles=['Todos os grupos','Sem grupo']+[r['name'] for r in self.data['groups'].values()]
        if self.active_group not in self.group_ids:self.active_group='*'
        choose=ttk.Combobox(bar,values=titles,state='readonly',width=20)
        choose.current(self.group_ids.index(self.active_group))
        def change(e):
            self.active_group=self.group_ids[choose.current()]
            self.ui.filter_accounts()
        choose.bind('<<ComboboxSelected>>',change)
        choose.pack(side='left')
        self.button(bar,'Grupos',self.groups).pack(side='left')
        for key,item in list(self.data['groups'].items())[:4]:
            def select(k=key):
                self.active_group='*' if self.active_group==k else k
                self.group_bar()
                self.ui.filter_accounts()
            b=self.button(bar,item['name'][:10],select)
            b.config(highlightthickness=2,highlightbackground=item['color'])
            b.group_key=key
            b.pack(side='left',padx=2)

    def assign(self,key,ids):
        if not ids:return self.notice('Selecione uma ou mais contas.')
        groups.assign(self.data,key,ids)
        self.changed('Grupo alterado')

    def groups(self):
        body=self.ui.dialog('Grupos')
        def edit(key=None):
            old=self.data['groups'].get(key,{})
            def save(v):
                if not re.fullmatch('#[0-9a-fA-F]{6}',v['color']):raise ValueError()
                groups.save(self.data,v['name'],v['color'],key)
                self.changed('Grupos')
                paint()
            self.form('Grupo',[('name','Nome',old.get('name','')),('color','Cor HEX',old.get('color','#8B5CF6'))],save)
        def delete(k):
            if self.confirm('Excluir grupo','Mover as contas para Sem grupo?'):
                groups.delete(self.data,k)
                self.changed('Grupo excluído')
                paint()
        def paint():
            for w in content.winfo_children():w.destroy()
            for k,r in self.data['groups'].items():
                ids=[int(uid) for uid,v in self.data['members'].items() if v==k and uid in self.ui.rows]
                row=tk.Frame(content,bg=self.ui.palette['surface'])
                row.pack(fill='x',pady=4)
                self.label(row,f"{r['name']} ({len(ids)})").pack(anchor='w')
                for title,fn in [('Atribuir seleção',lambda k=k:self.assign(k,self.ui.ids())),
                     ('Editar',lambda k=k:edit(k)),('Excluir',lambda k=k:delete(k))]:
                    self.button(row,title,fn).pack(side='left')
                m=tk.Menubutton(row,text='Ações ▾',bg=self.ui.palette['button'],fg=self.ui.palette['text'])
                menu=tk.Menu(m,tearoff=0)
                m.config(menu=menu)
                m.pack(side='left')
                for action in ('Abrir','Reconectar','Pausar','Cancelar fila'):
                    menu.add_command(label=action,command=lambda a=action,x=ids:self.action(a,x))
        self.button(body,'Novo grupo',edit).pack(anchor='w')
        self.button(body,'Tirar seleção do grupo',lambda:self.assign('',self.ui.ids())).pack(anchor='w')
        content=tk.Frame(body,bg=self.ui.palette['bg'])
        content.pack(fill='x')
        paint()

    def notes(self,uid=None):
        if uid is None:
            ids=self.ui.ids()
            if len(ids)!=1:return self.notice('Selecione uma conta.')
            uid=ids[0]
        old=self.data['notes'].get(str(uid),{})
        def save(v):
            if v['color'] and not re.fullmatch('#[0-9A-Fa-f]{6}',v['color']):raise ValueError()
            notes.save(self.data,uid,**v)
            self.changed('Apelido e notas')
        self.form('Apelido e notas',[('alias','Apelido • até 32 caracteres',old.get('alias','')),
            ('note','Nota • até 500 caracteres, sem dados sensíveis',old.get('note','')),
            ('color','Etiqueta HEX opcional',old.get('color',''))],save)

    def add_place(self,key=None,duplicate=False,callback=None):
        items=self.data['library']
        old=items.get(key,{})
        def save(v):
            k=library.save(items,**v,key=None if duplicate else key)
            self.changed('Destino salvo')
            if callback:callback()
            if not v['name'] and self.on('games'):
                def filled(result):
                    if k in items and not items[k]['name']:
                        items[k]['name']=result[0]
                        self.save()
                        if callback:callback()
                self.work(lambda:games.game(self.engine.root,int(v['place'])),filled,self.engine.net)
        self.form('Destino',[('place','Place ID',old.get('place',self.ui.place.get())),
                  ('name','Nome',old.get('name','')),('icon','Ícone',old.get('icon','◆')),
                  ('note','Nota',old.get('note','')),('favorite','Favorito',old.get('favorite',False))],save)

    def library(self):
        body=self.ui.dialog('Biblioteca de destinos')
        items=self.data['library']
        query=tk.StringVar(body)
        field=self.ui.entry(body)
        field.config(textvariable=query)
        field.pack(fill='x')
        sort=ttk.Combobox(body,state='readonly',values=['Favoritos','Recentes','Nome'])
        sort.current(0)
        sort.pack(anchor='w',pady=5)
        def use(k):
            place=library.choose(items[k])
            self.ui.place.delete(0,'end')
            self.ui.place.insert(0,place)
            self.save()
            body.winfo_toplevel().destroy()
        def delete(k):
            if self.confirm('Excluir destino','Excluir este destino?'):
                items.pop(k,None)
                self.save()
                paint()
        def recent():
            for value in self.ui.ui_prefs.get('destinations',[]):
                if not any(str(x['place'])==str(value) for x in items.values()):
                    try:library.save(items,value)
                    except ValueError:pass
            self.save()
            paint()
        self.button(body,'Adicionar',lambda:self.add_place(callback=paint)).pack(anchor='w')
        self.button(body,'Importar recentes',recent).pack(anchor='w')
        rows=tk.Frame(body,bg=self.ui.palette['bg'])
        rows.pack(fill='x')
        def paint(*_):
            if not rows.winfo_exists():return
            for w in rows.winfo_children():w.destroy()
            for k in library.ordered(items,query.get(),sort.get()):
                r=items[k]
                row=tk.Frame(rows,bg=self.ui.palette['surface'])
                row.pack(fill='x',pady=3)
                title='Destino oculto' if self.hidden_data else f"{r['icon']} {r['name'] or r['place']} · {r['uses']} usos"
                self.button(row,title[:28],lambda k=k:use(k)).pack(side='left')
                self.button(row,'Editar',lambda k=k:self.add_place(k,False,paint)).pack(side='left')
                self.button(row,'Duplicar',lambda k=k:self.add_place(k,True,paint)).pack(side='left')
                self.button(row,'Excluir',lambda k=k:delete(k)).pack(side='right')
        query.trace_add('write',paint)
        sort.bind('<<ComboboxSelected>>',paint)
        paint()

    def action(self,action,ids,place=None,done=None):
        if self.locked and action!='Pausar':return
        if action=='Cancelar fila':
            self.jobs.clear()
            return self.ui.run('/cancel',{})
        ids=list(dict.fromkeys(i for i in ids if str(i) in self.ui.rows))
        if not ids:return self.notice('Nenhuma conta disponível.')
        if action=='Fechar':self.event('Informação','Fechamento agendado iniciado')
        for uid in ids:
            row=self.ui.rows[str(uid)]
            profile=row.get('profile') or {}
            dest=place or profile.get('place') or row.get('place') or self.ui.place.get()
            if action not in ('Pausar','Fechar') and not str(dest).isdigit():
                self.notice('Defina o Place ID.')
                continue
            path={'Abrir':'/launch','Reconectar':'/reconnect','Fechar':'/close','Pausar':'/rejoin','Retomar':'/rejoin'}[action]
            payload={'ids':[uid],'place':int(dest) if str(dest).isdigit() and int(dest)>0 else 1,
                     'use_profiles':not bool(place),'disable':action=='Pausar',
                     'rejoin_delay':profile.get('delay',20),'max_attempts':profile.get('max_attempts',3)}
            self.jobs.append((path,payload,done))
        self.pump()

    def pump(self):
        if not self.jobs or getattr(self,'pumping',False):return
        if self.locked or self.ui.pending or self.ui.state.get('busy') or self.engine.link.blocked():
            if not getattr(self,'retry',None):
                def retry():
                    self.retry=None
                    self.pump()
                self.retry=self.root.after(2000,retry)
            return
        self.pumping=True
        path,payload,done=self.jobs.pop(0)
        def end(value,error):
            self.pumping=False
            if done:done('Falha' if error else 'Solicitada')
            self.engine.note(payload['ids'][0],'Falha na ação' if error else 'Ação solicitada')
            self.root.after(3500,self.pump)
        self.ui.dispatch(path,payload,end)

    def run_task(self,t):
        ids=schedule.targets(t,self.ui.rows,self.data['members'])
        def result(value):
            t['result']=value
            self.save()
        result('Na fila' if ids else 'Sem contas')
        if ids:self.action(t['action'],ids,t['place'],result)

    def timer(self):
        self.root.after(20000,self.timer)
        if not self.loaded or self.locked:return
        if self.on('schedule'):
            for t in tuple(self.data['schedule'].values()):
                stamp=schedule.due(t,datetime.now(),not getattr(self,'started',False))
                if stamp:
                    t['last']=stamp
                    self.save()
                    self.run_task(t)
            self.started=True
        if self.on('daily'):self.send_daily()

    def scheduler(self):
        body=self.ui.dialog('Agendador')
        tasks=self.data['schedule']
        def new():
            groups=list(self.data['groups'])
            places=list(self.data['library'])
            targets=['Seleção','Todas']+[str(i+1)+' · '+self.data['groups'][k]['name'] for i,k in enumerate(groups)]
            destinations=['Manual ou perfil']+[str(i+1)+' · '+str(self.data['library'][k]['name'] or self.data['library'][k]['place']) for i,k in enumerate(places)]
            def save(v):
                if len(tasks)>=50:raise ValueError()
                index=targets.index(v['target'])
                dest=destinations.index(v['destination'])
                place=self.data['library'][places[dest-1]]['place'] if dest else int(v['place'] or 0)
                t=schedule.make(v['name'],v['action'],[int(n)-1 for n in v['days'].split(',')],v['at'],
                   self.ui.ids() if index==0 else [],groups[index-2] if index>=2 else '',place,v['late'],index==1)
                if any(schedule.collide(other,t) for other in tasks.values()) and not self.confirm('Conflito','Existe uma tarefa no mesmo horário. Continuar?'):return False
                if t['action']=='Fechar' and not self.confirm('Fechamento automático','Permitir fechar os clientes selecionados neste horário?'):return False
                tasks[uuid4().hex]=t
                self.changed('Tarefa criada')
                paint()
            self.form('Nova tarefa',[('name','Nome',''),('action','Ação',list(schedule.ACTIONS)),('target','Alvo',targets),
                ('days','Dias • segunda 1 a domingo 7','1,2,3,4,5,6,7'),('at','Horário local','08:00'),
                ('destination','Destino',destinations),('place','Place ID',self.ui.place.get()),('late','Aceitar atraso de até 15 minutos',False)],save)
        self.button(body,'Nova tarefa',new).pack(anchor='w')
        rows=tk.Frame(body,bg=self.ui.palette['surface'])
        rows.pack(fill='x')
        def edit(k,action):
            t=tasks[k]
            if action=='delete':
                if self.confirm('Excluir','Excluir tarefa?'):tasks.pop(k)
            elif action=='run':
                if self.confirm('Executar agora',t['action']+' agora?'):self.run_task(t)
            else:t['active']=not t['active']
            self.save()
            paint()
        def paint():
            for w in rows.winfo_children():w.destroy()
            for k,t in tasks.items():
                self.label(rows,f"{t['name']} · {t['action']} · {t['at']} · {t['result']}").pack(anchor='w')
                bar=tk.Frame(rows,bg=self.ui.palette['surface'])
                bar.pack(fill='x')
                for label,op in [('Desativar' if t['active'] else 'Ativar','toggle'),('Executar agora','run'),('Excluir','delete')]:
                    self.button(bar,label,lambda k=k,op=op:edit(k,op)).pack(side='left')
        paint()
