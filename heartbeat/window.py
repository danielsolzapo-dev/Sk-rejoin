"""UI receives snapshots only via the existing Tk result queue."""
import tkinter as tk
from tkinter import ttk
from datetime import datetime
from .health import COLORS,LIMITS

def fmt(x,unit=''):
    return '—' if x is None else str(x)+unit

def attach(hub):
    ui=hub.ui
    if not hasattr(ui,'hb'):return
    from sk_settings.window import section, switch
    frame=section(ui,ui.advanced_page,'Heartbeat','heartbeat')
    modern=frame is not ui.advanced_page
    if not modern:
        frame=tk.Frame(ui.advanced_page,bg=ui.palette['surface'])
        frame.pack(fill='x',padx=14,pady=6)
        hub.label(frame,'Heartbeat').pack(side='left',padx=6)
    new=ui.hb_new=tk.BooleanVar(frame,ui.hb.c['new'])
    def change():
        wanted=new.get()
        def failed(_):
            new.set(not wanted)
            hub.notice('Não foi possível salvar o modo.')
        hub.work(lambda:ui.hb.configure({'new':wanted}),lambda _:hub.notice('Heartbeat atualizado'),failed=failed)
    control=switch(ui,frame,'Modo Novo',new,change,'Desativado, mantém o modo Clássico.',classic=ttk.Checkbutton)
    control.pack(fill='x') if modern else control.pack(side='left')
    import tracker_read
    ui.heartbeat_preferences = frame if modern else ui.advanced_page
    tracker_read.attach(hub)
    hub.button(frame,'Configurar e testar',ui.heartbeat).pack(side='right')

def show(ui):
    h=ui.features
    hb=ui.hb
    if h.locked:return
    old=getattr(ui,'hb_window',None)
    if old and old.winfo_exists():
        if old.winfo_viewable():
            old.lift()
            return
        old.destroy()
    body=ui.dialog('Heartbeat')
    win=ui.hb_window=body.winfo_toplevel()
    win.geometry(f'{min(round(930*ui.ui_scale),win.winfo_screenwidth()-90)}x{min(round(650*ui.ui_scale),win.winfo_screenheight()-120)}')
    p=ui.palette
    def line(parent):
        bar=tk.Frame(parent,bg=p['surface'])
        bar.pack(fill='x',pady=4)
        return bar
    def button(parent,text,fn):
        b=h.button(parent,text,fn)
        b.pack(side='left',padx=3)
        return b
    def label(parent,text):
        w=h.label(parent,text)
        w.pack(anchor='w',pady=3)
        return w
    def copy(text):
        if h.locked:return
        win.clipboard_clear()
        win.clipboard_append(text)
        notify('Copiado')
    def notify(text):
        if win.winfo_exists():notice.configure(text=text)
    def work(fn,done):
        def result(value):
            if win.winfo_exists() and not h.locked:done(value)
        h.work(fn,result,failed=lambda _:notify('Operação indisponível. Confira o serviço e os dados.'))
    header=line(body)
    status=h.label(header,'Verificando serviço…')
    status.pack(side='left',expand=True,fill='x')
    button(header,'Testar serviço',lambda:work(hb.test,notify))
    button(header,'Reiniciar serviço',lambda:work(hb.service.restart,lambda _:notify('Reinício solicitado')))
    notice=label(body,'')
    tabs=ttk.Notebook(body)
    tabs.pack(fill='both',expand=True)
    live,setup,config=[tk.Frame(tabs,bg=p['surface'],padx=10,pady=8) for _ in range(3)]
    for page,title in zip((live,setup,config),('Monitoramento','Como configurar','Configurações do Heartbeat')):
        tabs.add(page,text=title)
    columns=('Conta','Estado','Idade','Média','Perda','Servidor','Sinais','Rej.')
    box=line(live)
    table=ttk.Treeview(box,columns=columns,show='headings',height=8,selectmode='browse')
    for name,width in zip(columns,(130,165,64,64,65,104,55,48)):
        table.heading(name,text=name)
        table.column(name,width=int(width*ui.ui_scale),minwidth=42)
    for state,color in COLORS.items():table.tag_configure(state,foreground=p[color])
    y=ttk.Scrollbar(box,command=table.yview)
    y.pack(side='right',fill='y')
    x=ttk.Scrollbar(box,command=table.xview,orient='horizontal')
    x.pack(side='bottom',fill='x')
    table.configure(yscrollcommand=y.set,xscrollcommand=x.set)
    table.pack(fill='both',expand=True)
    summary=label(live,'Selecione uma conta')
    graph=tk.Canvas(live,height=58,bg=p['bg'],highlightthickness=0)
    graph.pack(fill='x')
    detail=label(live,'')
    detail.configure(wraplength=655)
    label(live,'Últimas 60 amostras    •    Verde: chegada     Amarelo: atraso     Vermelho: falta de sinal')
    cache={}
    snapshot={}
    def selected():
        ids=table.selection()
        return ids[0] if ids else None
    def report():
        rows=['SK Rejoin • Heartbeat • porta '+str(ui.port)]
        for i,item in enumerate(snapshot.get('rows',{}).values(),1):
            rows.append(f"Conta {i} | {item['state']} | idade {fmt(item['age'],'s')} | média {fmt(item['mean'],'s')} | perda {fmt(item['loss'],'%')} | rejeitados {item['rejected']}")
        copy('\n'.join(rows))
    button(line(live),'Copiar relatório do Heartbeat',report)
    address=f'http://127.0.0.1:{ui.port}/heartbeat'
    label(setup,'POST   '+address)
    label(setup,'JSON   •   userId, placeId e session   •   chave compartilhada em X-Heartbeat-Key')
    label(setup,'Opcionais   •   jobId, version, seq, interval, sentAt, status e campos clássicos')
    label(setup,'Use X-Heartbeat-Token apenas se ativar o pareamento na conta selecionada.')
    tools=line(setup)
    button(tools,'Copiar endereço',lambda:copy(address))
    def script(display):
        def ready(data,error):
            if error:return notify('Erro ao obter o script.')
            if not win.winfo_exists() or h.locked or h.hidden_data:return
            if not display:return copy(data['script'])
            field.config(state='normal')
            field.delete('1.0','end')
            field.insert('1.0',data['script'])
            field.config(state='disabled')
        if not h.hidden_data:ui.dispatch('/script',{},ready)
        else:notify('Desative a privacidade para acessar segredos.')
    button(tools,'Mostrar script',lambda:script(True))
    button(tools,'Copiar script',lambda:script(False))
    field=tk.Text(setup,height=5,bg=p['bg'],fg=p['text'],relief='flat')
    field.insert('1.0','Chave oculta • Mostrar script revela a chave local.')
    field.configure(state='disabled')
    field.pack(fill='x',pady=5)
    pairing=label(setup,'Selecione a conta em Monitoramento')
    secret=label(setup,'••••••••')
    def conceal(*_):
        secret.config(text='••••••••')
        field.configure(state='normal')
        field.delete('1.0','end')
        field.configure(state='disabled')
    tabs.bind('<<NotebookTabChanged>>',conceal)
    win.bind('<Unmap>',lambda e:conceal() if e.widget==win else None,add='+')
    def pair(action):
        key=selected()
        if not key or h.locked or h.hidden_data:return notify('Selecione uma conta e desative a privacidade.')
        if action in ('generate','disable'):
            if not h.confirm('Alterar pareamento','Gerar um token exige atualizar o remetente. A chave global continua obrigatória. Continuar?'):return
        conceal()
        def done(value):
            if selected()!=key or h.hidden_data:return
            if action=='copy' and value:copy(value)
            elif action=='show':secret.config(text=value or 'Sem token disponível')
            else:notify('Pareamento atualizado')
        work(lambda:hb.pair(int(key),'show' if action=='copy' else action),done)
    bar=line(setup)
    for title,op in [('Mostrar','show'),('Copiar','copy'),('Gerar novo','generate'),('Desativar','disable')]:
        button(bar,title,lambda op=op:pair(op))
    button(bar,'Ocultar',conceal)
    options={}
    def dispose(event):
        if event.widget is win:
            options.clear()
            snapshot.clear()
            cache.clear()
    win.bind('<Destroy>',dispose,add='+')
    bar=line(config)
    for key,title in [('new','Modo Novo'),('adaptive','Adaptativo'),('confirm','Confirmação em duas etapas')]:
        options[key]=tk.BooleanVar(config,hb.c[key])
        ttk.Checkbutton(bar,text=title,variable=options[key]).pack(side='left',padx=5)
    fields=line(config)
    for i,(key,title) in enumerate([('interval','Intervalo (s)'),('factor','Fator'),('margin','Margem (s)'),
            ('minimum','Mínimo (s)'),('grace','Primeiro sinal (s)'),('wake','Retomada (s)'),
            ('second','Segunda janela (s)'),('port','Porta preferencial')]):
        lo,hi=LIMITS[key]
        options[key]=tk.StringVar(fields,str(hb.c[key]))
        h.label(fields,f'{title}  ({lo}–{hi})').grid(row=i,column=0,sticky='w',pady=3)
        ttk.Entry(fields,textvariable=options[key],width=12).grid(row=i,column=1,padx=12)
    def save():
        try:
            data={k:int(v.get()) if k in LIMITS else v.get() for k,v in options.items()}
            if any(not lo<=data[k]<=hi for k,(lo,hi) in LIMITS.items()):raise ValueError()
        except ValueError:return notify('Confira os limites indicados.')
        def saved(_):
            ui.hb_new.set(data['new'])
            notify('Salvo. Reinicie o app para mudar a porta.' if data['port']!=ui.port else 'Configurações salvas')
        work(lambda:hb.configure(data),saved)
    button(line(config),'Salvar',save)
    label(config,'Desmarque Modo Novo para voltar ao Clássico. A porta muda na próxima abertura.')
    def paint(*_):
        key=selected()
        row=snapshot.get('rows',{}).get(key)
        if not row:
            summary.configure(text='Selecione uma conta')
            pairing.configure(text='Selecione uma conta em Monitoramento')
            detail.configure(text='')
            graph.delete('all')
            return
        pairing.config(text=cache[key][0]+'  •  '+('Pareamento ativo' if row['paired'] else 'Pareamento desativado'))
        summary.config(text=f"Jitter {fmt(row['jitter'],'s')}    •    Atrasos {row['late']}    •    Quedas {row['drops']}    •    Recuperação {fmt(row['recovery'],'s')}")
        seen=row['seen'].get('time') if isinstance(row['seen'],dict) else None
        when=datetime.fromtimestamp(seen).strftime('%d/%m %H:%M:%S') if isinstance(seen,(float,int)) and 0<seen<32503680000 else '—'
        history=' → '.join(str(place)+'/'+(job[:8] or '—') for place,job in row['servers'][-3:]) if not h.hidden_data else '•••'
        detail.config(text=f'Último sinal visto {when}    •    Destinos {history}')
        graph.delete('all')
        step=max(1,graph.winfo_width()/60)
        for i,sample in enumerate(row['timeline']):
            color,y={'ok':('success',19),'late':('warning',8),'lost':('error',2)}[sample]
            graph.create_rectangle(i*step+1,y,(i+1)*step,54,fill=p[color],outline='')
    table.bind('<<TreeviewSelect>>',paint)
    graph.bind('<Configure>',paint)
    def update(data):
        previous=snapshot.get('rows',{}).get(selected())
        if not config.winfo_ismapped():options['new'].set(ui.hb_new.get())
        snapshot.update(data)
        mode='Novo' if data['config']['new'] else 'Clássico'
        status.config(text=('● Ativo' if data['running'] else '● Parado')+f"   127.0.0.1:{ui.port}   •   {mode}   •   Rej. {data['rejected']}   •   Desconhecidos {data['unknown']}")
        for key in set(cache)-data['rows'].keys():
            table.delete(key)
            cache.pop(key)
        for key,r in data['rows'].items():
            name=h.name(ui.rows.get(key,{'username':key}))
            values=(name,r['state'],fmt(r['age'],'s'),fmt(r['mean'],'s'),fmt(r['loss'],'%'),
                    '•••' if h.hidden_data else r['server'] or '—',r['total'],r['rejected'])
            if cache.get(key)==values:continue
            cache[key]=values
            if not table.exists(key):table.insert('','end',iid=key)
            table.item(key,values=values,tags=(r['state'],))
        if not selected() and cache:
            ids=ui.table.selection()
            table.selection_set(ids[0] if ids and ids[0] in cache else next(iter(cache)))
        if previous!=data['rows'].get(selected()):paint()
    def tick():
        if not win.winfo_exists():return
        if win.winfo_viewable() and not h.locked and not getattr(win,'refreshing',False):
            win.refreshing=True
            def refreshed(data):
                win.refreshing=False
                if win.winfo_exists() and win.winfo_viewable() and not h.locked:update(data)
            h.work(hb.snapshot,refreshed,failed=lambda _:setattr(win,'refreshing',False))
        win.after(1000,tick)
    win.after(100,tick)
