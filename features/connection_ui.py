"""Shared native controls for both dashboards."""
import tkinter as tk
from .connection import number,window,ram_suggestion


class ConnectionUI:
    def __init__(self,h):
        self.h=h
        self.policy=h.engine.connection
        h.button(h.ui.advanced_page,'Conexão e fila',self.show).pack(anchor='w',padx=16,pady=6)

    def show(self):
        h=self.h
        if h.locked:return
        body=h.ui.dialog('Conexão e fila')
        status=h.label(body,'')
        status.pack(fill='x',pady=5)
        box=tk.Frame(body,bg=h.ui.palette['surface'])
        box.pack(fill='both',expand=True)

        def save(change):
            if h.locked:return False
            def saved(_):
                if body.winfo_exists():
                    status.config(text='Preferências salvas.')
                    draw()
            h.work(lambda:self.policy.save(**change(self.policy.data)),saved)

        def queue(slots):
            h.form('Limites de abertura',[
                ('slots','Aberturas simultâneas (1 a 20)',slots),
                ('interval','Intervalo mínimo em segundos (0 a 600)',self.policy.data['interval'])],
                lambda d:save_limits(number(d['slots'],1,20),number(d['interval'],0,600)))

        def save_limits(slots,interval):
            return save(lambda _:dict(slots=slots,interval=interval))

        def suggest(result,edit=False):
            if not body.winfo_exists() or h.locked:return
            if not result:
                status.config(text='Memória disponível não identificada.')
                return
            gb,n=result
            status.config(text=f'{gb} GB livres · sugestão de {n} abertura(s). Confirme em Salvar.')
            if edit:queue(n)

        def server():
            ids=[str(i) for i in h.ui.ids()]
            if not ids:
                status.config(text='Selecione uma ou mais contas antes de configurar.')
                return
            values={self.policy.data['servers'].get(k) for k in ids}
            initial=next(iter(values)) if len(values)==1 else None
            def apply(d):
                n=number(d['count'],1,5)
                def change(data):
                    servers=data['servers'].copy()
                    for key in ids:
                        if d['enabled']:servers[key]=n
                        else:servers.pop(key,None)
                    return dict(servers=servers)
                return save(change)
            h.form(f'Mesmo servidor · {len(ids)} conta(s) selecionada(s)',[
                ('enabled','Priorizar o mesmo servidor ao reconectar'+(' (valores mistos)' if len(values)>1 else ''),bool(initial)),
                ('count','Tentativas por conta (1 a 5)',initial or 2)],apply)

        def groups():
            return {k:f'{i} · '+('Grupo' if h.hidden_data else v['name'])
                    for i,(k,v) in enumerate(h.data['groups'].items(),1)}

        def add():
            labels={'':'Todas as contas',**groups()}
            def apply(d):
                key=next(k for k,v in labels.items() if v==d['group'])
                item=window(key,d['start'],d['end'])
                if item in self.policy.data['windows']:raise ValueError()
                return save(lambda state:dict(windows=state['windows']+[item]))
            h.form('Adicionar manutenção diária',[('group','Alcance',list(labels.values())),
                ('start','Início local (HH:MM)','03:00'),('end','Fim local (HH:MM)','04:00')],apply)

        def draw():
            for w in box.winfo_children():w.destroy()
            data=self.policy.data
            def label(text):h.label(box,text).pack(fill='x',pady=(9,2))
            def button(text,fn):h.button(box,text,fn).pack(anchor='w',pady=2)
            label(f"Fila · até {data['slots']} em andamento · intervalo mínimo de {data['interval']} s")
            button('Editar limites',lambda:queue(data['slots']))
            button('Sugerir pela memória livre',lambda:h.work(ram_suggestion,lambda r:suggest(r,True)))
            label('Reconexão · requer ID do servidor no Heartbeat. BLOCK ACC tem prioridade.')
            button('Mesmo servidor para a seleção',server)
            label('Manutenção diária · pausa apenas a reconexão automática')
            button('Adicionar horário',add)
            names={'':'Todas as contas',**groups()}
            for item in data['windows']:
                title=names.get(item['group'],'Grupo removido')
                button(f"Remover  ·  {item['start']} – {item['end']}  ·  {title}",
                       lambda r=item:save(lambda s:dict(windows=[v for v in s['windows'] if v!=r])))
        draw()
        h.work(ram_suggestion,suggest)
        return body
