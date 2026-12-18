import os
import time
import tkinter as tk
from tkinter import ttk,filedialog
from datetime import datetime,timedelta
from collections import deque

from . import daily, reports, logs, alerts, support, notifications, privacy
from .storage import write

class Monitor:
    def selected(self):
        self.health.pack_forget()
        if not self.on('resources') or self.hidden_data:return
        ids=self.ui.ids()
        if len(ids)==1:
            data=self.engine.resources.samples.get(ids[0])
            if data:
                self.health.config(text='%.0f MB  ·  %.1f%% CPU'%data[-1])
                self.health.pack(side='right')

    def sample(self):
        self.root.after(5000,self.sample)
        if not self.on('resources'):return
        ram,cpu=self.options.get('ram',0),self.options.get('cpu',0)
        ids=set(map(int,self.ui.rows)) if ram or cpu else set(self.ui.ids()) if self.ui.compact_panel.winfo_viewable() else set()
        def collect():
            for uid in ids:
                app=self.engine.app
                if self.engine.resources.sample(uid,app.BINDINGS.get(uid),app.windows.same_process,ram,cpu):
                    self.engine.signal('Erro','Consumo elevado por 60 segundos',uid)
        if ids:self.work(collect,lambda _:self.selected())

    def performance(self):
        body=self.ui.dialog('Consumo do cliente')
        c=tk.Canvas(body,width=460,height=200,bg=self.ui.palette['bg'],highlightthickness=0)
        c.pack(fill='x')
        def draw():
            if not c.winfo_exists():return
            ids=self.ui.ids()
            rows=list(self.engine.resources.samples.get(ids[0],[])) if len(ids)==1 else []
            c.delete('all')
            p=self.ui.palette
            if not rows:c.create_text(16,24,text='Selecione uma conta com processo identificado.',fill=p['text'],anchor='w')
            for i,name in enumerate(('RAM · MB','CPU · %')):
                if not rows:break
                values=[r[i] for r in rows]
                c.create_text(18,18+i*96,text=f'{name}    {values[-1]:.1f}',anchor='w',fill=p['text'])
                peak=max(1,max(values))
                if len(values)>1:c.create_line([(18+j*14,88+96*i-v*55/peak) for j,v in enumerate(values)],fill=p['accent'],width=2)
            c.after(5000,draw)
        draw()

    def statistics(self):
        body=self.ui.dialog('Atividade  /  Estatísticas')
        period=ttk.Combobox(body,values=['hoje','7 dias','30 dias','Personalizado'],state='readonly')
        period.current(0)
        period.pack(anchor='w')
        accounts=ttk.Combobox(body,values=['Todas']+[self.name(r) for r in self.ui.rows.values()],state='readonly')
        keys=list(self.ui.rows)
        accounts.current(0)
        accounts.pack(anchor='w')
        graph=tk.Canvas(body,bg=self.ui.palette['bg'],height=130,highlightthickness=0)
        graph.pack(fill='x',pady=8)
        tree=ttk.Treeview(body,columns=('id','online','reconexoes','quedas','disponibilidade'),show='headings',height=6)
        for key,title in zip(tree['columns'],('Conta','Online (s)','Reconexões','Quedas','Disponível %')):
            tree.column(key,width=90,minwidth=35)
            tree.heading(key,text=title)
        tree.pack(fill='x')
        data=[]
        def show(rows):
            if not tree.winfo_exists():return
            data[:]=rows
            tree.delete(*tree.get_children())
            graph.delete('all')
            graph.create_text(16,17,anchor='w',fill=self.ui.palette['text'],text=f"{len(rows)} contas  •  {sum(r['online'] for r in rows)/3600:.1f} h online  •  {sum(r['quedas'] for r in rows)} quedas")
            step=max(2,500/max(1,len(rows)))
            for i,r in enumerate(rows):
                vals=[self.identifier(r['id'])]+[r[k] if r[k]!=None else '—' for k in tree['columns'][1:]]
                tree.insert('','end',values=vals)
                x=14+i*step
                graph.create_rectangle(x,118,x+step*.7,118-(r['disponibilidade'] or 0)*.8,fill=self.ui.palette['primary'],outline='')
        def refresh(*_):
            if period.current()==3:
                try:
                    a=datetime.strptime(self.ask('Início','DD/MM/AAAA'),'%d/%m/%Y').timestamp()
                    b=(datetime.strptime(self.ask('Fim','DD/MM/AAAA'),'%d/%m/%Y')+timedelta(days=1)).timestamp()
                    if a>=b:raise ValueError()
                except (TypeError,ValueError):return self.notice('Período inválido.')
            else:a,b=daily.period(period.get())
            ids=[int(keys[accounts.current()-1])] if accounts.current()>0 else None
            self.work(lambda:self.engine.report(a,b,ids),show)
        def export():
            if not data:return self.notice('Sem dados para exportar.')
            def save(v):
                path=filedialog.asksaveasfilename(parent=self.root,defaultextension='.csv',filetypes=[('CSV','*.csv'),('Resumo','*.txt')])
                if not path:return False
                fields=[k for k in data[0] if v[k]]
                if not fields:raise ValueError()
                rows=list(data)
                version=self.ui.state.get('version','')
                self.work(lambda:reports.export(path,rows,fields,v['hidden'],version),lambda _:self.notice('Relatório salvo.'))
            self.form('Exportar período selecionado',[('hidden','Ocultar identificadores',self.hidden_data)]+[(k,k,True) for k in data[0]],save)
        period.bind('<<ComboboxSelected>>',refresh)
        accounts.bind('<<ComboboxSelected>>',refresh)
        self.button(body,'Atualizar',refresh).pack(side='left')
        if self.on('reports'):self.button(body,'Exportar CSV ou TXT',export).pack(side='right')
        refresh()

    def support(self):
        rows=list(self.ui.rows.values())
        version=self.ui.state.get('version','')
        def build():
            path=self.engine.root/'logs'/'events.log'
            lines=[]
            if path.exists():
                with path.open(encoding='utf8',errors='replace') as log:lines=list(deque(log,2000))
            diagnostic=self.engine.app.diagnostic()
            return support.build(self.store,rows,lines,version,diagnostic.get('checks',[]) if isinstance(diagnostic,dict) else diagnostic)
        def preview(files):
            text='\n\n'.join(name+'\n'+s[:240] for name,s in files.items())
            if not self.confirm('Conferir pacote de suporte',text+'\n\nSalvar este pacote localmente?'):return
            path=filedialog.asksaveasfilename(parent=self.root,defaultextension='.zip')
            if path:self.work(lambda:support.save(path,files),lambda _:self.notice('Pacote salvo localmente.'))
        self.work(build,preview)

    def open_logs(self):
        self.work(lambda:os.startfile(self.engine.root/'logs'))

    def clear_logs(self):
        if self.confirm('Limpar logs','Excluir os registros opcionais do SK Rejoin?'):
            def clear():self.engine.logger=logs.configure(self.engine.root/'logs',self.options,True)
            self.work(clear,lambda _:self.notice('Logs limpos.'))

    def options_form(self):
        fields=[('retention','Retenção das estatísticas em dias',90,1,3650),('logMB','MB por log',5,1,50),
            ('logCount','Quantidade de arquivos',5,1,20),('logDays','Dias de logs',30,1,3650),
            ('minDown','Mínimo de contas em queda',3,1,10000),('percent','Percentual de queda',40,1,100),
            ('ram','Alerta de RAM em MB • 0 desliga',0,0,999999),('cpu','Alerta de CPU em % • 0 desliga',0,0,100)]
        def save(v):
            checked={}
            for k,title,default,lo,hi in fields:
                n=int(v[k])
                if not lo<=n<=hi:raise ValueError()
                checked[k]=n
            self.options.update(checked)
            self.save()
            self.work(self.engine.configure)
        self.form('Limites',[(k,title+f' ({lo}–{hi})',self.options.get(k,d)) for k,title,d,lo,hi in fields],save)

    def event(self,kind,title,uid=None):
        if self.on('notifications'):
            if notifications.append(self.engine.notices,kind,uid,title):
                if not self.locked and not notifications.quiet(self.options):
                    if self.options.get('sound'+kind):
                        def sound():
                            import winsound
                            winsound.MessageBeep()
                        self.work(sound)
                    self.toast(title)
                if self.on('alerts'):self.alert(kind,title)
            self.persist_notices()

    def persist_notices(self):
        items=[i.copy() for i in self.engine.notices]
        self.top_buttons['notifications'].config(text='♢ '+str(sum(not i['read'] for i in items)))
        self.work(lambda:write(self.engine.root/'notices.json',{'items':items}))

    def toast(self,title):
        if len(self.floaters)>=4 or not self.root.winfo_viewable():return
        w=tk.Toplevel(self.root)
        w.overrideredirect(True)
        w.transient(self.root)
        w.geometry(f"300x46+{max(0,self.root.winfo_rootx()+self.root.winfo_width()-318)}+{max(0,self.root.winfo_rooty()+50+54*len(self.floaters))}")
        self.label(w,self.text(title)).pack(fill='both',expand=True)
        self.floaters.append(w)
        def close():
            if w in self.floaters:self.floaters.remove(w)
            if w.winfo_exists():w.destroy()
        self.root.after(4200,close)

    def inbox(self):
        body=self.ui.dialog('Notificações')
        combo=ttk.Combobox(body,values=['Todas','Informação',*alerts.TYPES],state='readonly')
        combo.current(0)
        combo.pack(anchor='w')
        bar=tk.Frame(body,bg=self.ui.palette['surface'])
        bar.pack(fill='x')
        rows=tk.Frame(body,bg=self.ui.palette['surface'])
        rows.pack(fill='x')
        def read(item):
            item['read']=True
            self.persist_notices()
            key=str(item['uid'])
            if key in self.ui.rows:
                self.ui.search.set('')
                self.ui.deck.filter(0)
                self.ui.table.selection_set(key)
                self.ui.table.see(key)
            else:self.ui.history()
            paint()
        def action(clear):
            if clear:
                if not self.confirm('Limpar','Limpar notificações?'):return
                self.engine.notices.clear()
            else:
                for item in self.engine.notices:item['read']=True
            self.persist_notices()
            paint()
        def paint(*_):
            for w in rows.winfo_children():w.destroy()
            day=''
            for item in self.engine.notices:
                if combo.current() and item['kind']!=combo.get():continue
                d=datetime.fromtimestamp(item['time'])
                if d.date()!=day:
                    day=d.date()
                    self.label(rows,d.strftime('%d/%m/%Y')).pack(anchor='w',pady=5)
                title=('● ' if not item['read'] else '')+d.strftime('%H:%M  ')+self.text(item['title'])+f"  ×{item['count']}"
                self.button(rows,title,lambda i=item:read(i)).pack(fill='x')
        self.button(bar,'Marcar todas como lidas',lambda:action(False)).pack(side='left')
        self.button(bar,'Limpar',lambda:action(True)).pack(side='left')
        self.button(bar,'Não perturbe e sons',self.quiet_form).pack(side='right')
        combo.bind('<<ComboboxSelected>>',paint)
        paint()

    def quiet_form(self,discord=False):
        prefix='discord' if discord else ''
        def save(v):
            for k in ('from','to'):
                if v[prefix+k]:datetime.strptime(v[prefix+k],'%H:%M')
            if discord:v['gap']=max(0,int(v['gap']))
            self.options.update(v)
            self.save()
        fields=[(prefix+k,t,self.options.get(prefix+k,d)) for k,t,d in [('silent','Silenciar',False),('from','Início HH:MM',''),('to','Fim HH:MM','')]]
        if discord:fields.append(('gap','Intervalo mínimo em segundos',self.options.get('gap',60)))
        key='send' if discord else 'sound'
        fields.extend((key+k,('Enviar • ' if discord else 'Som • ')+k,self.options.get(key+k,False)) for k in alerts.TYPES)
        self.form('Alertas do Discord' if discord else 'Não perturbe e sons',fields,save)

    def discord_options(self):
        body=self.ui.dialog('Discord • alertas')
        self.label(body,self.delivery).pack()
        self.button(body,'Tipos e horários',lambda:self.quiet_form(True)).pack()
        def test():
            if self.confirm('Prévia','Enviar ao webhook configurado a mensagem “SK Rejoin • teste de aviso”?'):
                self.send('SK Rejoin • teste de aviso')
        self.button(body,'Enviar teste',test).pack()

    def send(self,title,done=None):
        def result(ok):
            self.delivery='Enviado' if ok else 'Falha ao enviar'
            self.notice(self.delivery)
            if done:done(ok)
        self.work(lambda:alerts.send(title),result,self.engine.sender,lambda _:result(False))

    def alert(self,kind,title):
        now=time.monotonic()
        if not self.options.get('send'+kind) or notifications.quiet(self.options,prefix='discord'):return
        if now-self.alert_times.get(kind,-100000)<self.options.get('gap',60):return
        self.alert_times[kind]=now
        self.send(title)

    def daily_options(self):
        def save(v):
            datetime.strptime(v['dailyAt'],'%H:%M')
            self.options.update(v)
            self.save()
        self.form('Resumo do Discord',[('automatic','Enviar pelo webhook diariamente',self.options.get('automatic',False)),
            ('dailyAt','Horário local HH:MM',self.options.get('dailyAt','08:00')),('hideDiscord','Ocultar identificadores',self.options.get('hideDiscord',True))],save)

    def send_daily(self):
        t=datetime.now()
        date=t.strftime('%Y-%m-%d')
        if not self.options.get('automatic') or self.options.get('lastDaily')==date or self.last_daily==date:return
        if t.strftime('%H:%M')!=self.options.get('dailyAt','08:00') or notifications.quiet(self.options,prefix='discord'):return
        self.last_daily=date
        def ready(text):
            if not text or not self.on('daily'):return
            self.options['lastDaily']=date
            self.save()
            self.send(text)
        self.work(lambda:self.engine.summary('ontem'),ready)

    def tick(self):
        self.root.after(1000,self.tick)
        minutes=self.options.get('idle',0)
        if self.require_pin() and minutes and time.monotonic()-self.last_input>60*minutes:self.lock()
        if self.locked:
            for w in self.root.winfo_children():
                if isinstance(w,tk.Toplevel) and w.winfo_viewable():w.withdraw()
