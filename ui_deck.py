"""Views of the existing account table. No network or account persistence."""
from collections import deque
import math
from ui_text import display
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
        self.image_key=None
        self.image=None
        self.drag=None
        self.history=deque(maxlen=60)
        self.last=-1
        self.favorite_filter=False
        self.filters=None
        self.hit=[]
        self.cards=tk.Canvas(ui.table.master,highlightthickness=0,takefocus=True)
        self.scroll=ttk.Scrollbar(self.cards,command=self.cards.yview)
        self.cards.config(yscrollcommand=self.scroll.set)
        self.cards.bind('<MouseWheel>',self.wheel)
        self.cards.bind('<Button-1>',self.select)
        self.cards.bind('<B1-Motion>',self.motion)
        self.cards.bind('<ButtonRelease-1>',self.drop)
        self.cards.bind('<Button-3>',self.context)
        self.cards.bind('<Double-Button-1>',self.double)
        self.cards.bind('<Control-a>',lambda e:ui.select_all())
        self.cards.bind('<Control-c>',lambda e:ui.copy_account('username'))
        self.cards.bind('<Delete>',lambda e:ui.remove())
        self.cards.bind('<Motion>',self.hover)
        self.cards.bind('<Leave>',lambda e:self.hover(None))
        self.chart=tk.Canvas(ui.metrics_frame,highlightthickness=0)
        self.chart.place(relwidth=1,relheight=1)
        self.chart.bind('<Button-1>',self.metric)
        self.chart.config(cursor='hand2')
        self.pills=tk.Frame(ui.filters_frame.master)
        self.pills.pack(fill='x',after=ui.filters_frame,pady=(1,6))
        self.pill_buttons=[]
        # Menu indices are independent of the four header metrics.
        self.pill_indices=(0,1,6,2,4,None)
        for i,name in zip(self.pill_indices,('Todas','Conectadas','Desconectadas','Aguardando','Com erro','Favoritas')):
            b=tk.Button(self.pills,text=display(name),command=lambda n=i:self.filter(n),relief='flat',bd=0,padx=7,pady=3,cursor='hand2')
            b.pack(side='left',padx=(0,6))
            self.pill_buttons.append(b)
        self.chooser=next(w for w in ui.filters_frame.winfo_children() if isinstance(w,ttk.Combobox))
        self.panel=tk.Canvas(ui.compact_panel,height=100,highlightthickness=0,width=1)
        ui.current_account.grid_remove()
        self.panel.grid(row=0,column=0,sticky='ew',pady=6)
        self.remove=tk.Button(ui.compact_panel,text=display('Remover conta'),command=ui.remove,
                              relief='flat',cursor='hand2',pady=5)
        self.remove.grid(row=10,column=0,sticky='ew',pady=6)
        ui.accounts_heading.pack_forget()
        self.buttons=[]
        for name in reversed(MODES):
            b=tk.Button(ui.filters_frame,text=display(name),command=lambda m=name:self.switch(m),
                        bd=0,relief='flat',padx=8,pady=4,cursor='hand2')
            b.pack(side='right',padx=2)
            self.buttons.append(b)
        self.star=self.pill_buttons[-1]

        ui.install_tooltip(self.star,'Mostrar favoritas na grade')
        for w in (self.cards,self.chart,self.panel,ui.table.master.master):
            w.bind('<Configure>',lambda e:self.update(),add='+')
        self.update()

    def switch(self,mode):
        if mode!='Grade' and self.favorite_filter:
            self.favorite_filter=False
            self.ui.filter_accounts()
        self.mode=mode
        self.ui.ui_prefs['viewV1']=mode
        self.ui.persist_ui()
        self.update()

    def only_favorites(self):
        self.favorite_filter=not self.favorite_filter
        self.ui.filter_accounts()
        self.switch('Grade')

    def metric(self,e):
        if e.y>62:return
        i=min(3,int(4*e.x/max(1,self.chart.winfo_width())))
        self.filter((0,1,2,4)[i])

    def filter(self,idx):
        if idx is None:
            self.only_favorites()
            return
        self.favorite_filter=False
        chooser=self.chooser
        chooser.current(0 if chooser.current()==idx else idx)
        self.ui.filter_accounts()

    def update(self):
        if hasattr(self.ui,'dashboard'):self.ui.dashboard.schedule()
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

    def double(self,e):
        h=getattr(self.ui,'features',None)
        hit=self.locate(e)
        if h and h.on('notes') and hit and h.data['notes'].get(hit[1]) and 28<hit[3]<52:
            h.notes(hit[1])
        else:self.ui.connection_details()

    def context(self,e):
        hit=self.locate(e)
        if hit:self.ui.account_context(e,hit[1])

    def select(self,e):
        self.drag=None
        hit=self.locate(e)
        if not hit:
            if self.mode=='Lista' and self.cards.canvasy(e.y)<34:
                fraction=e.x/max(1,self.cards.winfo_width()-15)
                for start,column in reversed([(0,'account'),(.31,'server'),(.52,'connected'),(.67,'status')]):
                    if fraction>=start:
                        self.ui.sort_by(column)
                        self.update()
                        break
            return
        i,key,right,top=hit
        ui=self.ui
        if top<40 and right<33:return self.context(e)
        if top<40 and right<65:
            fav=ui.ui_prefs.setdefault('favoritesV1',[])
            if key in fav:fav.remove(key)
            else:fav.append(key)
            ui.persist_ui()
            ui.filter_accounts()
            self.update()
            return
        if self.mode=='Grade' and not e.state&5:self.drag=key
        self.cards.focus_set()
        keys=[item[-1] for item in self.hit]
        if e.state&1 and self.anchor in keys:
            a,b=sorted((i,keys.index(self.anchor)))
            ui.table.selection_set(keys[a:b+1])
        else:
            self.anchor=key
            if e.state&4 or (self.mode=='Lista' and e.x<36):ui.table.selection_toggle(key)
            else:ui.table.selection_set(key)
        ui.table.focus(key)
        ui.table.see(key)
        self.update()

    def motion(self,e):
        self.cards.delete('destination')
        hit=self.locate(e)
        if self.drag and hit and hit[1]!=self.drag:
            x,y,_,y1,_=self.hit[hit[0]]
            self.cards.create_line(x,y,x,y1,width=3,fill=self.ui.palette['accent'],tags='destination')

    def drop(self,e):
        self.cards.delete('destination')
        hit=self.locate(e)
        key,self.drag=self.drag,None
        h=getattr(self.ui,'features',None)
        if key and h and h.on('groups'):
            target=h.root.winfo_containing(e.x_root,e.y_root)
            if hasattr(target,'group_key'):return h.assign(target.group_key,[key])
        keys=[item[-1] for item in self.hit]
        if key not in keys or not hit or key==hit[1]:return
        keys.remove(key)
        keys.insert(hit[0],key)
        saved=self.ui.ui_prefs.get('orderV1',[])
        self.ui.ui_prefs['orderV1']=keys+[k for k in saved if k not in keys]
        self.ui.persist_ui()
        self.update()

    def wheel(self,event):
        if self.cards.yview() != (0.0,1.0):
            self.cards.yview_scroll(-int(event.delta/120),'units')
            if hasattr(self.ui,'features'):self.ui.features.media.request()
        return 'break'

    def fit_scroll(self,height):
        # Tk can move a scroll region shorter than the viewport below the origin.
        c=self.cards
        viewport=max(1,c.winfo_height())
        c.configure(scrollregion=(0,0,c.winfo_width(),max(height,viewport)),
                    yscrollincrement=24 if height>viewport else 0)
        if height>viewport:
            self.scroll.place(relx=1,anchor='ne',relheight=1)
        else:
            c.yview_moveto(0)
            self.scroll.place_forget()

    def draw(self):
        self.job=None
        ui=self.ui
        if getattr(ui,'dashboard',None) and ui.dashboard.active:return
        p=ui.palette
        mode=ui.ui_prefs.get('viewV1','Grade')
        if mode not in MODES:mode='Grade'
        if self.mode!=mode or getattr(self,'last_palette',None)!=p or getattr(self,'shown',None)!=mode:
            self.mode=self.shown=mode
            self.cards.yview_moveto(0)
            self.last_palette=p.copy()
            ttk.Style(ui.root).configure(ui.table.cget('style') or 'Treeview',rowheight=round((21 if mode=='Compacto' else 39)*ui.ui_scale))
        for b in self.buttons:
            active=b.cget('text')==display(mode)
            b.config(bg=p['selection' if active else 'surface'],fg=p['accent' if active else 'muted'],
                     activebackground=p['hover'],activeforeground=p['text'])
        self.pills.config(bg=p['bg'])
        for idx,b in zip(self.pill_indices,self.pill_buttons):
            on=(self.favorite_filter and mode=='Grade') if idx is None else (not self.favorite_filter and self.chooser.current()==idx)
            b.config(bg=p['primary' if on else 'surface'],fg=p['primary_text' if on else 'text'],
                     activebackground=p['hover'],activeforeground=p['text'])

        self.ui.filters_frame.config(bg=p['bg'])
        self.remove.config(bg=mix(p['surface'],p['error'],.08),fg=p['error'])
        short=ui.table.master.master.winfo_height()<440
        ui.metrics_frame.grid_rowconfigure(0,minsize=60 if short else 136)
        self.panel.config(height=54 if short else 120)
        if hasattr(ui,'features'):
            ui.features.media.keep.clear()
            media=ui.features.media
            if mode=='Compacto' or media.compact:
                media.compact_rows(media.viewport() if mode=='Compacto' else set())
            media.request()
        self.summary()
        self.detail()
        if mode=='Compacto' or not ui.rows:
            self.fit_scroll(0)
            self.cards.place_forget()
            return
        if not self.cards.winfo_manager():
            self.cards.place(relwidth=1,relheight=1)
            self.cards.tk.call('raise',self.cards._w)
        if mode=='Lista':self.list_view()
        else:self.grid()

    def sample(self):
        now=int(time.monotonic())
        if now!=self.last and self.ui.root.winfo_viewable():
            self.history.append(sum(semantic_state(row)=='online' for row in self.ui.rows.values()))
            self.last=now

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
        for i,(name,token,icon) in enumerate([('Total de contas','accent','♙'),('Conectadas','success','✓'),('Aguardando','warning','…'),('Com erro','error','!')]):
            x=i*w/4+2
            color=p[token]
            rounded(c,x,1,w/4-7,55,p['surface'],p['border'])
            c.create_oval(x+10,12,x+44,46,fill=mix(p['surface'],color,.16),outline='')
            label(c,x+27,28,icon,color,19,True,'center')
            label(c,x+54,18,counts[i],p['text'],22,True)
            label(c,x+54,40,display(name),p['muted'],12)
        if h<110:return
        rounded(c,2,63,w-6,h-65,p['surface'],p['border'])
        label(c,16,80,display('Contas conectadas'),p['text'],13,True)
        label(c,w-18,80,display('Últimas 60 amostras'),p['muted'],11,False,'e')
        if len(self.history)<2:
            c.create_line(16,h-15,w-18,h-15,fill=p['muted'],dash=(3,5))
            label(c,w/2,h-32,'Aguardando dados',p['muted'],12,False,'center')
            return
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
            c.create_oval(w-75,14,w-45,44,fill=mix(p['surface'],p['accent'],.85),outline='')
            for i in range(30):
                x=i*113%max(1,w)
                y=(i*79)%32
                c.create_oval(x,y,x+1,y+1,outline=p['muted'])
            for k in range(3):
                pts=[(x,36+9*k+9*math.sin(x/31+k)+6*math.sin(x/13)) for x in range(0,w+10,8)]
                c.create_polygon([(0,h)]+pts+[(w+9,h)],fill=mix(p['surface'],p['primary'],.42-k*.18),outline='')
        if not row:
            label(c,w/2,h*.77,'Selecione uma conta' if not chosen else f'{len(chosen)} selecionadas',p['text'],15,True,'center')
            return
        hub=getattr(self.ui,'features',None)
        name=hub.name(row) if hub else row.get('username') or chosen[0]
        color=p[STATES[semantic_state(row)][1]]
        size=min(h-6,round(104*self.ui.ui_scale),max(48,w-158))
        cause=hub and hub.on('causes') and row.get('cause')
        if h>82:
            size=min(size,h-6-22*int(bool(row.get('heartbeat')))-22*int(bool(cause)))
        size=max(24,size)
        center=8+size/2
        cy=h-4-size/2
        skin=hub and hub.media.face(chosen[0],True) is not None
        if skin:
            c.create_rectangle(7,h-size-5,size+9,h-3,tags='avatar_outline',outline='')
            hub.media.draw(c,chosen[0],center,cy,size,True)
        else:
            cy=h-min(32,h/2)
            c.create_oval(11,cy-24,59,cy+24,tags='avatar_outline',fill=p['surface'],outline=color,width=2)
            label(c,35,cy,name[:2].upper(),p['accent'],17,True,'center')
        left=size+16 if skin else 73
        if hub:
            hub.media.paint(c,chosen[0],row,36,h-32,46,None,None,(max(1,w),max(1,h)))
            if hub.on('causes') and row.get('cause'):
                label(c,12,14,'Causa provável: '+row['cause'],p['text'],12,True)
        if row.get('heartbeat') and h>82:
            from heartbeat.window import fmt
            r=row['heartbeat']
            label(c,10,(34 if cause else 12) if skin else h-68,f"Sinal {fmt(r['age'],'s')}  ·  Média {fmt(r['mean'],'s')}  ·  Perda {fmt(r['loss'],'%')}",p['text'],11,True)
        label(c,left,h-43,name[:20],p['text'],16,True)
        label(c,left,h-21,'User ID   '+(hub.identifier(chosen[0]) if hub else chosen[0]),p['muted'],12)

    def list_view(self):
        ui=self.ui
        c=self.cards
        c.config(bg=ui.palette['bg'])
        c.delete('all')
        p=ui.palette
        w=max(1,c.winfo_width()-15)
        c.create_rectangle(0,0,w,34,fill=p['button'],outline='')
        for anchor,title in [(32,'Usuário'),(.31*w,'Servidor'),(.52*w,'Tempo'),(.67*w,'Status'),(w-63,'Ações')]:
            label(c,anchor,17,display(title),p['text'],12,True)
        keys=ui.table.get_children()
        self.hit=[]
        selected=set(ui.table.selection())
        fav=ui.ui_prefs.get('favoritesV1',[])
        for i,key in enumerate(keys):
            row=ui.rows[key]
            hub=getattr(ui,'features',None)
            name=hub.name(row) if hub else row.get('username') or key
            alias=hub.data['notes'].get(key,{}).get('alias','') if hub and hub.on('notes') else ''
            if hub and hub.on('games') and not hub.hidden_data:alias=alias or hub.media.names.get(int(key),'')
            y=35+i*47
            self.hit.append((1,y,w,y+46,key))
            status,token=STATES[semantic_state(row)]
            if row.get('status')=='Desconectada':status,token='Desconectada','muted'
            if row.get('heartbeat'):
                from heartbeat.health import COLORS
                status=row['heartbeat']['state']
                token=COLORS[status]
                if status.startswith('Aguardando'):status='Aguardando'
            fill=p['selection' if key in selected else 'surface']
            c.create_rectangle(1,y,w,y+46,fill=fill,outline=p['accent' if key in selected else 'border'],tags='tile'+key)
            label(c,15,y+22,'☑' if key in selected else '☐',p['accent'],16,False,'center')
            c.create_oval(31,y+7,63,y+39,fill=p['alternate'],outline=p[token],width=2)
            if not hub or not hub.media.draw(c,key,47,y+23,min(29,round(29*self.ui.ui_scale))):
                label(c,47,y+23,name[:2].upper(),p['text'],12,True,'center')
            if hub:hub.media.paint(c,key,row,47,y+23,29,None,None)
            if alias:label(c,72,y+33,alias[:18],p['muted'],11)
            label(c,72,y+(14 if alias else 22),name[:max(6,int((w*.31-78)/8))],p['text'],13,True)
            server=(row.get('jobId') or '—')[:10]
            label(c,.31*w,y+22,hub.identifier(server) if hub else server,p['muted'],12)
            dur=row.get('connected')
            label(c,.52*w,y+22,'—' if dur is None else f'{dur//3600}h {dur//60%60:02}m',p['text'],12)
            label(c,.67*w,y+22,'● '+status,p[token],12)
            label(c,w-45,y+22,'★' if key in fav else '☆',p['warning' if key in fav else 'muted'],17,False,'center')
            label(c,w-16,y+22,'•••',p['muted'],12,True,'center')
        height=36+len(keys)*47
        self.fit_scroll(height)

    def backdrop(self,w,h,options):
        path=self.ui.ui_prefs.get('backgroundV1')
        if not isinstance(path,str) or not path or path.startswith(('\\','//')):return
        key=(path,w,h,options['blur'],options['dim'])
        if self.image_key!=key:
            self.image_key=key
            self.image=None
            try:from PIL import Image, ImageFilter, ImageOps, ImageTk, ImageEnhance
            except ImportError:return
            try:
                with Image.open(path) as src:
                    if src.width*src.height>25000000:return
                    img=ImageOps.fit(src.convert('RGB'),(w,h))
                    img=img.filter(ImageFilter.GaussianBlur(options['blur']))
                    img=ImageEnhance.Brightness(img).enhance(1-options['dim']/100)
                    self.image=ImageTk.PhotoImage(img,master=self.cards)
            except (OSError,ValueError,Image.DecompressionBombError):
                self.ui.notice.config(text='Não foi possível abrir o fundo da grade.')
        if self.image:self.cards.create_image(0,0,image=self.image,anchor='nw')

    def grid(self):
        c=self.cards
        ui=self.ui
        p=ui.palette
        c.config(bg=p['bg'])
        c.delete('all')
        w=max(1,c.winfo_width()-15)
        cols=max(1,w//320)
        width=w/cols
        options={key:widget.get() for key,(widget,_) in ui.visual_scales.items()}
        step=options['density']
        radius=options['radius']
        fav=ui.ui_prefs.get('favoritesV1',[])
        order={key:i for i,key in enumerate(ui.ui_prefs.get('orderV1',[]))}
        keys=sorted(ui.table.get_children(),key=lambda k:(k not in fav,order.get(k,len(order))))
        self.backdrop(w,max(1,c.winfo_height()),options)
        if self.favorite_filter:keys=[k for k in keys if k in fav]
        self.hit=[]
        if not keys:label(c,w/2,45,'Nenhuma conta encontrada',p['muted'],14,False,'center')
        selected=set(ui.table.selection())
        for i,key in enumerate(keys):
            x=(i%cols)*width+3
            y=(i//cols)*step+3
            end=x+width-10
            row=ui.rows[key]
            status,token=STATES[semantic_state(row)]
            if row.get('status')=='Desconectada':status,token='Desconectada','muted'
            hub=getattr(ui,'features',None)
            name=hub.name(row) if hub else row.get('username') or key
            alias=hub.data['notes'].get(key,{}).get('alias','') if hub and hub.on('notes') else ''
            if hub and hub.on('games') and not hub.hidden_data:alias=alias or hub.media.names.get(int(key),'')
            self.hit.append((x,y,end,y+step-9,key))
            fill=mix(p['selection' if key in selected else 'surface'],p['bg'],options['glass']/100)
            shade=mix(p['bg'],'#000000',options['shadow']/100)
            if options['shadow']:rounded(c,x,y+3,width-10,step-9,shade,shade,radius)
            rounded(c,x,y,width-10,step-9,fill,p['accent' if key in selected else 'border'],radius,'tile'+key)
            radius_face=min(27,max(19,round(23*ui.ui_scale*(step/100)**.5)))
            cx,cy=x+35,y+36
            c.create_oval(cx-radius_face,cy-radius_face,cx+radius_face,cy+radius_face,outline=p[token],width=2,fill=p['alternate'])
            if not hub or not hub.media.draw(c,key,cx,cy,2*radius_face-4):
                label(c,cx,cy,name[:2].upper(),p['accent'],15,True,'center')
            label(c,x+70,y+22,name[:max(8,int((width-152)/options['font']*1.65))],p['text'],options['font'],True)
            if alias:label(c,x+70,y+42,alias[:19],p['muted'],11)
            if hub and hub.on('causes') and row.get('cause'):status=row['cause']
            if row.get('heartbeat'):
                from heartbeat.health import COLORS
                status=row['heartbeat']['state']
                token=COLORS[status]
                if status.startswith('Aguardando'):status='Aguardando'
            label(c,end-14 if alias else x+70,y+44,'●  '+status,p[token],11,False,'e' if alias else 'w')
            label(c,end-45,y+20,'★' if key in fav else '☆',p['warning' if key in fav else 'muted'],18,False,'center')
            label(c,end-17,y+18,'•••',p['muted'],12,True,'center')
            place=(row.get('profile') or {}).get('place') or '—'
            game='Place ID   '+str(hub.identifier(place) if hub else place)[:18]
            if hub:
                hub.media.paint(c,key,row,x+35,y+36,42,x+22,y+step-25)
                if hub.on('games') and not hub.hidden_data:
                    game=hub.media.games.get(row.get('place') or place,(game,None))[0]
            label(c,x+(38 if hub and hub.on('games') else 15),y+step-25,game[:26],p['muted'],12)
            dur=row.get('connected')
            label(c,end-14,y+step-25,'—' if dur is None else f'{dur//3600}h {dur//60%60:02}m',p['text'],12,False,'e')
        height=((len(keys)+cols-1)//cols)*step
        self.fit_scroll(height)
