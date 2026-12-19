"""Plain-text GitHub release cards. Never execute release content."""
import json
from pathlib import Path
import sys
import tkinter as tk
import update
from ui_text import display


def notes(page):
    url=f'https://api.github.com/repos/danielsolzapo-dev/Sk-rejoin/releases?per_page=10&page={page}'
    items=json.loads(update._read_limited(url,2_000_000,12))
    if not isinstance(items,list):raise ValueError()
    return [(str(i.get('tag_name',''))[:45],str(i.get('published_at',''))[:10],
             str(i.get('body') or 'Sem notas.').strip()[:12000]) for i in items if isinstance(i,dict)]


def controls(h,body):
    ui=h.ui
    def rollback():
        if not h.locked and h.confirm('Voltar à versão anterior','Verificar a cópia com o manifesto assinado no GitHub e reiniciar? Versões antigas podem não reconhecer a pasta personalizada.'):
            ui.run('/install',{'rollback':True},lambda _:ui.root.destroy())
    back=h.button(body,'Voltar para a versão anterior',rollback)
    back.pack(anchor='w',pady=6)
    back.config(state='disabled')
    status=h.label(body,display('Disponível após atualização da edição instalada.'))
    status.pack(anchor='w')
    def ready(old):
        if old and back.winfo_exists():
            back.config(state='normal')
            status.config(text='Versão guardada · v'+old)
    if getattr(sys,'frozen',False):h.work(lambda:update.previous(Path(sys.executable).resolve()),ready)
    panel=tk.Frame(body,bg=ui.palette['surface'])
    page=1
    def fetch():
        more.config(state='disabled',text=display('Carregando…'))
        def failed(_):
            if more.winfo_exists():more.config(state='normal',text=display('Tentar carregar notas novamente'))
        def show(rows):
            nonlocal page
            if not panel.winfo_exists():return
            for tag,date,text in rows:
                box=tk.Frame(panel,bg=ui.palette['surface'],highlightthickness=1,highlightbackground=ui.palette['border'])
                box.pack(fill='x',pady=5)
                heading=h.label(box,tag+'   ·   '+date)
                heading.config(fg=ui.palette['accent'],font=('Segoe UI',11,'bold'))
                heading.pack(anchor='w',padx=9,pady=5)
                highlights='\n'.join(line.strip().lstrip('#* -') for line in text.splitlines() if line.strip())
                label=h.label(box,highlights)
                label.config(wraplength=460,justify='left')
                label.pack(anchor='w',padx=9,pady=5)
            page+=1
            more.config(state='normal' if len(rows)==10 else 'disabled',text=display('Mais versões' if len(rows)==10 else 'Fim das notas'))
        h.work(lambda:notes(page),show,failed=failed)
    more=h.button(body,'Notas das versões no GitHub',fetch)
    more.pack(anchor='w',pady=8)
    panel.pack(fill='x')
