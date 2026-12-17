"""Views of the existing account table. No network or account persistence."""
from collections import deque
import math
import time
import tkinter as tk
from tkinter import ttk
from ui_refinement import semantic_state

MODES = ('Grade', 'Lista', 'Compacto')
STATES = {'online': ('Conectada', 'success'), 'loading': ('Aguardando','warning'),
          'block': ('Atenção','warning'), 'error': ('Erro','error'), 'offline': ('Sem sinal','muted')}


def mix(a,b,t):
    return '#' + ''.join('%02x' % round(int(a[i:i+2],16)*(1-t)+int(b[i:i+2],16)*t)
                         for i in (1,3,5))


def rounded(c,x,y,w,h,color,border,r=13,tag=''):
    c.create_polygon(x+r,y,x+w-r,y,x+w,y,x+w,y+r,x+w,y+h-r,x+w,y+h,
                     x+w-r,y+h,x+r,y+h,x,y+h,x,y+h-r,x,y+r,x,y,
                     smooth=True,splinesteps=18,fill=color,outline=border,tags=tag)


def label(c,x,y,text,color,size=13,bold=False,anchor='w'):
    c.create_text(x,y,text=text,fill=color,anchor=anchor,
                  font=('Segoe UI',-int(size),'bold' if bold else 'normal'))


class Deck:
    def __init__(self,ui):
        self.ui=ui
        self.mode=None
        self.job=None
        self.anchor=None
        self.history=deque(maxlen=60)
        self.last=-1
        self.favorite_filter=False
        self.filters=None
        self.hit=[]
        self.cards=tk.Canvas(ui.table.master,highlightthickness=0,takefocus=True)
        self.scroll=ttk.Scrollbar(self.cards,command=self.cards.yview)
        self.cards.config(yscrollcommand=self.scroll.set)
        self.cards.bind('<MouseWheel>',lambda e:self.cards.yview_scroll(-int(e.delta/120),'units'))
        self.cards.bind('<Button-1>',self.select)
        self.cards.bind('<Button-3>',self.context)
        self.cards.bind('<Double-Button-1>',lambda e:ui.connection_details())
        self.cards.bind('<Control-a>',lambda e:ui.select_all())
        self.cards.bind('<Delete>',lambda e:ui.remove())
        self.cards.bind('<Motion>',self.hover)
        self.cards.bind('<Leave>',lambda e:self.hover(None))
        self.chart=tk.Canvas(ui.metrics_frame,highlightthickness=0)
        self.chart.place(relwidth=1,relheight=1)
        self.chart.bind('<Button-1>',self.metric)
        self.panel=tk.Canvas(ui.compact_panel,height=100,highlightthickness=0,width=1)
        ui.current_account.grid_remove()
        self.panel.grid(row=0,column=0,sticky='ew',pady=6)
        self.remove=tk.Button(ui.compact_panel,text='Remover conta',command=ui.remove,
                              relief='flat',cursor='hand2',pady=5)
        self.remove.grid(row=10,column=0,sticky='ew',pady=6)
        ui.accounts_heading.pack_forget()
        self.buttons=[]
        for name in reversed(MODES):
            b=tk.Button(ui.filters_frame,text=name,command=lambda m=name:self.switch(m),
                        bd=0,relief='flat',padx=8,pady=4,cursor='hand2')
            b.pack(side='right',padx=2)
            self.buttons.append(b)
        self.star=tk.Button(ui.filters_frame,text='☆',bd=0,command=self.only_favorites,cursor='hand2')
        self.star.pack(side='right',padx=2)
        ui.install_tooltip(self.star,'Mostrar favoritas na grade')
        for w in (self.cards,self.chart,self.panel,ui.table.master.master):
            w.bind('<Configure>',lambda e:self.update(),add='+')
        self.update()

    def switch(self,mode):
        self.mode=mode
        self.ui.ui_prefs['viewV1']=mode
        self.ui.persist_ui()
        self.update()

    def only_favorites(self):
        self.favorite_filter=not self.favorite_filter
        self.switch('Grade')

    def metric(self,e):
        if e.y>62:return
        i=min(3,int(4*e.x/max(1,self.chart.winfo_width())))
        chooser=next(w for w in self.ui.filters_frame.winfo_children() if isinstance(w,ttk.Combobox))
        idx=(0,1,2,4)[i]
        chooser.current(0 if chooser.current()==idx else idx)
        self.ui.filter_accounts()

    def update(self):
        if self.job is None:self.job=self.ui.root.after_idle(self.draw)

    def locate(self,e):
        if e is not None:
            y=self.cards.canvasy(e.y)
            for i,(x0,y0,x1,y1,key) in enumerate(self.hit):
                if x0<=e.x<=x1 and y0<=y<=y1:return i,key,x1-e.x,y-y0
        return None

    def hover(self,e):
        if not self.ui.ui_prefs.get('effectsEnabled',True):return
        hit=self.locate(e)
        old=getattr(self,'hovered',None)
        if old is not None:
            self.cards.itemconfig('tile'+old,outline=self.ui.palette['accent' if old in self.ui.table.selection() else 'border'])
        self.hovered=hit[1] if hit else None
        if hit:self.cards.itemconfig('tile'+hit[1],outline=self.ui.palette['accent'])

    def context(self,e):
        hit=self.locate(e)
        if hit:self.ui.account_context(e,hit[1])

    def select(self,e):
        hit=self.locate(e)
        if not hit:return
        i,key,right,top=hit
        ui=self.ui
        if top<40 and right<33:return self.context(e)
        if top<40 and right<65:
            fav=ui.ui_prefs.setdefault('favoritesV1',[])
            if key in fav:fav.remove(key)
            else:fav.append(key)
            ui.persist_ui()
            self.update()
            return
        self.cards.focus_set()
        keys=[item[-1] for item in self.hit]
        if e.state&1 and self.anchor in keys:
            a,b=sorted((i,keys.index(self.anchor)))
            ui.table.selection_set(keys[a:b+1])
        else:
            self.anchor=key
            if e.state&4:ui.table.selection_toggle(key)
            else:ui.table.selection_set(key)
        ui.table.focus(key)
        ui.table.see(key)
        self.update()

    def draw(self):
        self.job=None
        ui=self.ui
        p=ui.palette
        mode=ui.ui_prefs.get('viewV1','Grade')
        if mode not in MODES:mode='Grade'
        if self.mode!=mode or getattr(self,'last_palette',None)!=p or getattr(self,'shown',None)!=mode:
            self.mode=self.shown=mode
            self.last_palette=p.copy()
            ttk.Style(ui.root).configure(ui.table.cget('style') or 'Treeview',rowheight=round((21 if mode=='Compacto' else 39)*ui.ui_scale))
        for b in self.buttons:
            active=b.cget('text')==mode
            b.config(bg=p['selection' if active else 'surface'],fg=p['accent' if active else 'muted'],
                     activebackground=p['hover'],activeforeground=p['text'])
        self.star.config(text='★' if self.favorite_filter else '☆',fg=p['warning'],bg=p['surface'])
        self.remove.config(bg=mix(p['surface'],p['error'],.08),fg=p['error'])
        short=ui.table.master.master.winfo_height()<440
        ui.metrics_frame.grid_rowconfigure(0,minsize=60 if short else 136)
        self.panel.config(height=62 if short else 117)
        self.summary()
        self.detail()
        if mode!='Grade' or not ui.rows:
            self.cards.place_forget()
            return
        if not self.cards.winfo_manager():
            self.cards.place(relwidth=1,relheight=1)
            self.cards.tk.call('raise',self.cards._w)
        self.grid()

    def summary(self):
        c=self.chart
        p=self.ui.palette
        c.config(bg=p['bg'])
        c.delete('all')
        w,h=c.winfo_width(),c.winfo_height()
        if w<100:return
        states=[semantic_state(r) for r in self.ui.rows.values()]
        online=states.count('online')
        counts=[len(states),online,states.count('loading'),states.count('error')]
        for i,(name,token,icon) in enumerate([('Total de contas','accent','♙'),('Conectadas','success','✓'),('Aguardando','warning','◷'),('Com erro','error','!')]):
            x=i*w/4+2
            color=p[token]
            rounded(c,x,1,w/4-7,55,p['surface'],p['border'])
            c.create_oval(x+10,12,x+44,46,fill=mix(p['surface'],color,.16),outline='')
            label(c,x+27,28,icon,color,19,True,'center')
            label(c,x+54,18,counts[i],p['text'],22,True)
            label(c,x+54,40,name,p['muted'],12)
        now=int(time.monotonic())
        if self.ui.state and now!=self.last:
            self.history.append(online)
            self.last=now
        if h<110:return
        rounded(c,2,63,w-6,h-65,p['surface'],p['border'])
        label(c,16,80,'Contas conectadas',p['text'],13,True)
        label(c,w-18,80,'Últimas 60 amostras',p['muted'],11,False,'e')
        if not self.history:return
        values=list(self.history)
        peak=max(1,len(states),max(values))
        pts=[(16+(w-34)*i/max(1,len(values)-1),h-11-v*(h-105)/peak) for i,v in enumerate(values)]
        if len(pts)>1:
            c.create_polygon([(16,h-9)]+pts+[(w-18,h-9)],fill=mix(p['surface'],p['primary'],.28),outline='')
            c.create_line(pts,fill=p['accent'],width=2,smooth=True)
        x,y=pts[-1]
        c.create_oval(x-3,y-3,x+3,y+3,fill=p['accent'],outline='')

    def detail(self):
        c=self.panel
        p=self.ui.palette
        c.delete('all')
        w,h=c.winfo_width(),c.winfo_height()
        if w<50:return
        c.config(bg=p['surface'])
        chosen=self.ui.table.selection()
        row=self.ui.rows.get(chosen[0],{}) if len(chosen)==1 else {}
        for i in range(36):
            c.create_rectangle(0,i*h/36,w,(i+1)*h/36+1,fill=mix(p['primary'],p['surface'],.32+.68*i/36),outline='')
        if h>85:
            for k in range(3):
                pts=[(x,36+9*k+9*math.sin(x/31+k)+6*math.sin(x/13)) for x in range(0,w+10,8)]
                c.create_polygon([(0,h)]+pts+[(w+9,h)],fill=mix(p['surface'],p['primary'],.42-k*.18))
        if not row:
            label(c,w/2,h/2,'Selecione uma conta' if not chosen else f'{len(chosen)} selecionadas',p['text'],15,True,'center')
            return
        name=row.get('username') or chosen[0]
        color=p[STATES[semantic_state(row)][1]]
        c.create_oval(11,h-57,61,h-7,fill=p['surface'],outline=color,width=2)
        label(c,36,h-32,name[:2].upper(),p['accent'],17,True,'center')
        label(c,73,h-43,name[:20],p['text'],16,True)
        label(c,73,h-21,'User ID   '+chosen[0],p['muted'],12)

    def grid(self):
        c=self.cards
        ui=self.ui
        p=ui.palette
        c.config(bg=p['bg'])
        c.delete('all')
        w=max(1,c.winfo_width()-15)
        cols=max(1,w//282)
        width=w/cols
        fav=ui.ui_prefs.get('favoritesV1',[])
        keys=sorted(ui.table.get_children(),key=lambda k:k not in fav)
        if self.favorite_filter:keys=[k for k in keys if k in fav]
        self.hit=[]
        if not keys:label(c,w/2,45,'Nenhuma conta encontrada',p['muted'],14,False,'center')
        selected=set(ui.table.selection())
        for i,key in enumerate(keys):
            x=(i%cols)*width+3
            y=(i//cols)*104+3
            end=x+width-10
            row=ui.rows[key]
            status,token=STATES[semantic_state(row)]
            name=row.get('username') or key
            self.hit.append((x,y,end,y+95,key))
            rounded(c,x,y,width-10,95,p['selection' if key in selected else 'surface'],
                    p['accent' if key in selected else 'border'],14,'tile'+key)
            c.create_oval(x+12,y+13,x+58,y+59,outline=p[token],width=2,fill=p['alternate'])
            label(c,x+35,y+36,name[:2].upper(),p['accent'],15,True,'center')
            label(c,x+70,y+22,name[:18],p['text'],15,True)
            label(c,x+70,y+44,'●  '+status,p[token],12)
            label(c,end-45,y+20,'★' if key in fav else '☆',p['warning' if key in fav else 'muted'],18,False,'center')
            label(c,end-17,y+18,'•••',p['muted'],12,True,'center')
            place=(row.get('profile') or {}).get('place') or '—'
            label(c,x+15,y+76,'Place ID   '+str(place)[:18],p['muted'],12)
            dur=row.get('connected')
            label(c,end-14,y+76,'—' if dur is None else f'{dur//3600}h {dur//60%60:02}m',p['text'],12,False,'e')
        height=((len(keys)+cols-1)//cols)*104
        c.configure(scrollregion=(0,0,w,height),yscrollincrement=24)
        if height>c.winfo_height():self.scroll.place(relx=1,anchor='ne',relheight=1)
        else:self.scroll.place_forget()

