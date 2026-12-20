"""Optional native dashboard. Account state and selection belong to Desktop."""
from collections import deque
from ui_text import display
from ui_brand import icon as brand_icon
from datetime import datetime
from math import ceil
import time
import tkinter as tk
from tkinter import font, simpledialog
from ui_deck import rounded, mix
from theme import readable_ink
from ui_refinement import semantic_state

LIGHT=dict(bg='#F6F8FB',surface='#FFFFFF',ink='#101828',muted='#52627B',line='#DCE3EF',
           accent='#3457D5',soft='#E8EEFF',online='#15803D',loading='#B45309',error='#B42318',
           offline='#64748B',star='#E58905',control='#EFF3F8',on='#FFFFFF')
DARK=dict(bg='#080808',surface='#141414',sidebar='#101010',ink='#FFFFFF',muted='#BBBBBB',line='#292929',
          accent='#B499FF',soft='#302442',online='#4ADE80',loading='#FBBF24',error='#FB7185',
          offline='#A3A3A3',star='#FBBF24',control='#242424',on='#080808')
LABELS={'online':'Conectada','loading':'Aguardando','error':'Com erro','offline':'Desconectada'}
GLYPHS={'online':'✓','loading':'…','error':'!','offline':'–'}
FILTERS=[('Todas',0),('Conectadas',1),('Desconectadas',6),('Aguardando',2),('Com erro',4),('Favoritas',None)]


def state(row):
    if row.get('status')=='Desconectada':return 'offline'
    kind=semantic_state(row)
    if kind=='error':return kind
    if kind=='block' or row.get('connection')=='Carregando':return 'loading'
    if row.get('connected') is not None and row.get('connection')!='Carregando':return 'online'
    return kind


def strength(row):
    age=row.get('age')
    if age is None or state(row) in ('offline','error'):return 0
    return 4 if age<=5 else 3 if age<=10 else 2 if age<=15 else 1 if age<20 else 0


def elapsed(seconds):
    if seconds is None:return '—'
    total=int(seconds)
    return f'{total//3600} h {(total//60)%60:02} min' if total>=3600 else f'{total//60} min {total%60:02} s'


class Dashboard:
    def __init__(self,ui):
        self.ui=ui
        self.h=getattr(ui,'features',None)
        self.c=c=tk.Canvas(ui.workspace,highlightthickness=0,bd=0,takefocus=True)
        self.active=False
        self.offset=0
        self.visible=set()
        self.boxes={}
        self.keys=[]
        self.history=deque(maxlen=1440)
        self.signals={}
        self.sync=None
        self.failure=False
        self.job=None
        self.hover=self.focus=self.drag=self.anchor=None
        self.fonts={}
        families=set(font.families(ui.root))
        self.title='Montserrat' if 'Montserrat' in families else 'Segoe UI'
        self.body='Open Sans' if 'Open Sans' in families else 'Segoe UI'
        self.entry=tk.Entry(c,textvariable=ui.search,relief='flat',bd=0,highlightthickness=0)
        self.entry.bind('<FocusIn>',self.schedule)
        self.entry.bind('<FocusOut>',self.schedule)
        self.entry.bind('<Escape>',lambda _:ui.search.set(''))
        self.entry.bind('<Return>',lambda _:c.focus_set())
        self.entry.bind('<KeyRelease>',self.suggest)
        self.entry.bind('<FocusOut>',self.hide_suggest,add='+')
        self.hints=None
        self.return_button=tk.Button(ui.header_tools,text=display('Interface: Nova'),command=lambda:self.switch(True),
                                     relief='flat',cursor='hand2',padx=7,pady=3)
        self.return_button.pack(side='right',padx=3)
        c.bind('<Configure>',self.schedule)
        c.bind('<Button-1>',self.click)
        c.bind('<ButtonRelease-1>',self.drop)
        c.bind('<Double-Button-1>',self.double)
        c.bind('<Button-3>',self.context)
        c.bind('<Motion>',self.motion)
        c.bind('<Leave>',lambda e:self.highlight(None))
        c.bind('<MouseWheel>',self.scroll)
        c.bind('<B1-Motion>',self.motion)
        c.bind('<KeyPress>',self.keyboard)
        if getattr(self.h,'personal',None):self.h.personal.attach(c)
        ui.table.bind('<<TreeviewSelect>>',self.schedule,add='+')
        self.switch(ui.ui_prefs.get('dashboardV2','nova')=='nova',False)

    def switch(self,active,save=True):
        ui=self.ui
        self.active=active
        self.hover=self.focus=None
        if active:
            ui.app_shell.grid_remove()
            self.c.grid(row=0,column=0,sticky='nsew')
            self.c.focus_set()
        else:
            self.hide_suggest()
            self.c.grid_remove()
            self.c.delete('all')
            ui.app_shell.grid()
            ui.workspace.config(bg=ui.palette['bg'])
            ui.root.configure(bg=ui.palette['bg'])
            ui.table.focus_set()
            ui.deck.update()
        if save:
            ui.filter_accounts()
            ui.ui_prefs['dashboardV2']='nova' if active else 'classic'
            ui.persist_ui()
        if self.h:self.h.media.request()
        self.schedule()

    def option(self,key,value):
        if key=='novaDark' and self.h and self.h.personal.auto.active:
            self.h.personal.save(mode='Manual')
            self.h.personal.auto.check()
        self.ui.ui_prefs[key]=value
        self.ui.persist_ui()
        self.schedule()

    def schedule(self,*_):
        if not self.active:
            p=self.ui.palette
            self.return_button.config(bg=p['button'],fg=p['text'],activebackground=p['hover'],activeforeground=p['text'])
        elif self.job is None:self.job=self.c.after_idle(self.draw)

    def received(self,error):
        self.failure=bool(error)
        if not error:
            now=int(time.time())
            self.sync=now
            rows=self.ui.rows
            point=(now,sum(state(r)=='online' for r in rows.values()))
            if self.history and self.history[-1][0]//60==now//60:self.history[-1]=point
            else:self.history.append(point)
            for k in self.signals.keys()-rows.keys():del self.signals[k]
            for key,row in rows.items():
                series=self.signals.setdefault(key,deque(maxlen=60))
                if not series or series[-1][0]!=now:series.append((now,strength(row)))
        self.schedule()

    def hit(self,e):
        x,y=e.x/self.s,e.y/self.s
        for key,(l,t,r,b,_) in reversed(self.boxes.items()):
            if l<=x<r and t<=y<b:return key

    def highlight(self,key):
        if key!=self.hover:
            self.hover=key
            self.c.config(cursor='hand2' if key else '')
            self.schedule()

    def motion(self,e):
        if self.drag=='scroll':
            self.offset=round(self.maximum*max(0,min(1,(e.y/self.s-self.top)/self.height)))
            self.schedule()
        else:self.highlight(self.hit(e))

    def click(self,e):
        key=self.hit(e)
        self.focus=None
        self.c.focus_set()
        if key:
            if key.startswith('row:') and self.mode=='Grade':self.drag=key[4:]
            if key=='scroll':self.drag='scroll'
            self.boxes[key][-1](e)
        self.schedule()

    def double(self,e):
        key=self.hit(e)
        if key and key.startswith('row:'):self.ui.connection_details()
        elif key in ('graph','theme','search'):self.click(e)

    def context(self,e):
        key=self.hit(e)
        if key and key.startswith('row:'):self.ui.account_context(e,key[4:])

    def drop(self,e):
        src,self.drag=self.drag,None
        target=self.hit(e)
        if src not in self.keys or not target or not target.startswith('row:'):return
        dest=target[4:]
        if src==dest:return
        order=self.keys.copy()
        idx=order.index(dest)
        order.remove(src)
        order.insert(idx,src)
        self.option('orderV1',order+[k for k in self.ui.ui_prefs.get('orderV1',[]) if k not in order])

    def scroll(self,e):
        self.offset=max(0,min(self.maximum,self.offset+(-1 if e.delta>0 else 1)*max(1,abs(e.delta)//120)*self.step))
        self.schedule()
        return 'break'

    def keyboard(self,e):
        if e.state&4:return
        items=list(self.boxes)
        if not items:return
        if e.keysym in ('Up','Down','Next','Prior'):
            self.offset=max(0,min(self.maximum,self.offset+(-1 if e.keysym in ('Up','Prior') else 1)*(self.height if e.keysym in ('Next','Prior') else self.step)))
        elif e.keysym in ('Left','Right','Tab','ISO_Left_Tab'):
            index=items.index(self.focus) if self.focus in items else -1
            self.focus=items[(index+(-1 if e.keysym in ('Left','ISO_Left_Tab') or e.state&1 else 1))%len(items)]
        elif e.keysym in ('Return','space') and self.focus in self.boxes:self.boxes[self.focus][-1](e)
        else:return
        self.schedule()
        return 'break'

    def select(self,key,e,toggle=False):
        table=self.ui.table
        if e.state&1 and self.anchor in self.keys:
            a,b=sorted((self.keys.index(self.anchor),self.keys.index(key)))
            table.selection_set(self.keys[a:b+1])
        elif toggle or e.state&4:table.selection_toggle(key)
        else:table.selection_set(key)
        self.anchor=key
        self.schedule()

    def edit_place(self):
        if self.private:return
        field=self.ui.place
        value=simpledialog.askstring('Destino','Place ID para a abertura (respeita a opção de usar perfis)',initialvalue=field.get(),parent=self.ui.root)
        if value is None:return
        value=value.strip()
        if not value.isascii() or not value.isdigit() or len(value)>16 or int(value)==0:
            self.ui.notice.config(text='Informe um Place ID válido.')
            return
        field.delete(0,'end')
        field.insert(0,value)
        self.ui.validate_destination()
        self.schedule()

    def favorite(self,key):
        fav=self.ui.ui_prefs.setdefault('favoritesV1',[])
        if key in fav:fav.remove(key)
        else:fav.append(key)
        self.ui.persist_ui()
        self.ui.filter_accounts()

    def filter(self,index):
        d=self.ui.deck
        d.favorite_filter=index is None and not d.favorite_filter
        d.chooser.current(index or 0)
        self.offset=0
        self.ui.filter_accounts()

    def popup(self,menu,e):
        menu.tk_popup(e.x_root,e.y_root)

    def groups(self,e):
        h=self.h
        menu=tk.Menu(self.c,tearoff=False)
        def choose(gid):
            h.active_group=gid
            h.group_bar()
            self.ui.filter_accounts()
        if h.on('groups'):
            for gid,name in [('*','Todos os grupos'),('','Sem grupo')]+[(k,v['name']) for k,v in h.data['groups'].items()]:
                menu.add_command(label=name,command=lambda k=gid:choose(k))
            menu.add_separator()
            menu.add_command(label='Gerenciar grupos',command=h.groups)
        else:
            def enable():
                h.variables['groups'].set(True)
                h.change('groups')
                if h.on('groups'):h.groups()
            menu.add_command(label='Ativar e gerenciar grupos',command=enable)
        if h.account_tools.cfg['advanced']:
            menu.add_separator()
            menu.add_command(label='Salvar visão',command=h.account_tools.save_view)
            for name,q in h.account_tools.cfg['views'].items():
                menu.add_command(label=name,command=lambda v=q:h.account_tools.view(v))
            menu.add_command(label='Limpar filtros',command=lambda:h.account_tools.view(''))
        try:self.popup(menu,e)
        finally:menu.destroy()

    def hide_suggest(self,*_):
        if self.hints:self.hints.destroy()
        self.hints=None

    def suggest(self,e):
        self.hide_suggest()
        if not self.h or self.h.hidden_data or not self.h.account_tools.cfg['advanced'] or e.keysym in ('Escape','Return'):return
        from features.account_tools import SUGGESTIONS
        import shlex
        prefix,_,part=self.ui.search.get().rpartition(' ')
        if not part:return
        options=list(SUGGESTIONS)+['grupo:'+g['name'] for g in self.h.data['groups'].values()]
        choices=[v for v in options if v.casefold().startswith(part.casefold()) and v!=part][:5]
        if not choices:return
        self.hints=tk.Frame(self.c,bg=self.p['line'])
        self.hints.place(in_=self.entry,x=0,rely=1)
        def choose(v):
            self.ui.search.set((prefix+' '+shlex.quote(v)+' ').lstrip())
            self.hide_suggest()
        for v in choices:
            self.h.button(self.hints,v,lambda s=v:choose(s)).pack(fill='x')

    def face(self,x,y,size,key,body=False):
        row=self.ui.rows[key]
        name=self.h.name(row) if self.h else row['username']
        color=self.p['accent'] if body else ['#3457D5','#0F766E','#B45309','#B42318','#64748B'][int(key)%5]
        self.c.create_oval(x-size/2,y-size/2,x+size/2,y+size/2,fill=color,outline=self.p[state(row)],width=2)
        if self.h and self.h.media.draw(self.c,key,x,y,round((size-2)*self.s),body):return
        self.txt(x,y,name[:2].upper(),size*.36,'on' if body else '#FFFFFF',True,'center')


    def color(self,k):return self.p.get(k,k)

    def rect(self,x,y,w,h,fill,r=9,border=None):
        rounded(self.c,x,y,w,h,self.color(fill),self.color(border or fill),min(r,h/2,w/2))

    def txt(self,x,y,value,size=12,color='ink',bold=False,anchor='w',limit=None,raw=False):
        if color=='accent':
            color=self.p.get('detail','accent')
        face=self.title if bold and size>=16 else self.body
        spec=(face,-max(9,round(size*self.s)),'bold' if bold else 'normal')
        value=str(value if raw else display(value))
        if limit:
            if spec not in self.fonts:self.fonts[spec]=font.Font(self.c,font=spec)
            measure=self.fonts[spec].measure
            if measure(value)>limit*self.s:
                value=value[:int(limit/size*2)]
                while value and measure(value+'…')>limit*self.s:value=value[:-1]
                value+='…'
        self.c.create_text(x,y,text=value,fill=self.color(color),font=spec,anchor=anchor)

    def line(self,x,y,X,Y,color='line',width=1):
        self.c.create_line(x,y,X,Y,fill=self.color(color),width=width)

    def zone(self,key,x,y,w,h,fn):
        if fn:self.boxes[key]=(x,y,x+w,y+h,fn)

    def btn(self,key,x,y,w,h,title,fn,fill='control',fg='ink',size=12,bold=True,r=8):
        active=key==self.hover
        if not fn:fill,fg='control','muted'
        elif active:fill=mix(self.color(fill),self.p['ink'],.10)
        self.rect(x,y,w,h,fill,r)
        shift=0
        if key in ('launch','reconnect'):
            img=brand_icon(self.c,'roblox',17*self.s)
            if img:
                shift=img.width()/self.s+6
                self.c.create_image(x+shift/2+6,y+h/2,image=img)
        self.txt(x+(w+shift)/2,y+h/2,title,size,fg,bold,'center',w-7-shift)
        self.zone(key,x,y,w,h,fn)

    def badge(self,x,y,key,w=110):
        kind=state(self.ui.rows[key])
        fill=mix(self.p['surface'],self.p[kind],.18 if self.dark else .12)
        self.rect(x,y-11,w,22,fill,11)
        self.txt(x+9,y,GLYPHS[kind]+'  '+display(LABELS[kind]),11,kind,True)

    def bars(self,x,y,row):
        n=strength(row)
        for i in range(4):
            h=4+i*4
            self.c.create_rectangle(x+6*i,y+8-h,x+6*i+3,y+8,fill=self.p['accent' if i<n else 'line'],outline='')

    def draw(self):
        self.job=None
        if not self.active or self.c.winfo_width()<50:return
        ui=self.ui
        h=self.h
        if h and h.locked:return
        prefs=ui.ui_prefs
        self.dark=prefs.get('novaDark',False)
        auto=getattr(getattr(getattr(h,'personal',None),'auto',None),'active',None)
        if auto:self.dark=auto!='white'
        self.p=p=DARK if self.dark else LIGHT
        if not auto:
            # Light/dark controls the neutral surfaces. Use the actual selected
            # color for fills, with a separate readable tint for text and lines.
            from sk_settings.themes import contrast
            accent=ui.palette['primary']
            if prefs.get('theme') in ('black','white'):
                accent='#FFFFFF' if self.dark else '#000000'
            soft=mix(p['surface'],accent,.17 if self.dark else .11)
            detail=accent
            for step in range(1,11):
                if min(contrast(detail,soft),contrast(detail,p['surface'])) >= 4.5:
                    break
                detail=mix(accent,p['ink'],step/10)
            self.p=p=dict(p,accent=accent,detail=detail,on=readable_ink(accent),soft=soft)
        if auto:
            colors=ui.palette
            self.p=p=dict(p,bg=colors['bg'],sidebar=colors['surface'],surface=colors['surface'],ink=colors['text'],
                          accent=colors['primary'],on=colors['primary_text'],soft=colors['selection'],
                          muted=colors['muted'],control=colors['button'],line=colors['border'])
        c=self.c
        c.delete('all')
        c.config(bg=p['bg'])
        self.boxes={}
        if h:h.media.keep.clear()
        s=self.s=min(max(1,ui.ui_scale),c.winfo_width()/1000,c.winfo_height()/580)
        W,H=c.winfo_width()/s,c.winfo_height()/s
        side=max(134,min(184,W*.135))
        panel=min(375,max(272,W*.289))
        x=side+18
        right=W-panel-16
        width=right-x-16
        self.mode=prefs.get('novaView','Lista')
        self.private=bool(h and h.hidden_data)
        if self.private:self.hide_suggest()
        ui.workspace.config(bg=p['bg'])
        ui.root.configure(bg=p['bg'])
        # Navigation and app-wide controls.
        self.rect(0,0,side,H,p.get('sidebar',p['surface']),0)
        self.line(side,0,side,H)
        logo=brand_icon(c,'header',30*s)
        if logo:c.create_image(30,29,image=logo)
        else:
            self.rect(15,14,30,30,'accent',8)
            self.txt(30,29,'SK',13,'on',True,'center')
        self.txt(53,29,'SK Rejoin',15,'ink',True)
        for i,(name,nav) in enumerate(ui.sidebar_nav.items()):
            y=68+i*43
            key='nav'+str(i)
            active=i==0
            if active or self.hover==key:self.rect(10,y,side-20,36,'soft' if active else 'control')
            col='accent' if active else 'muted'
            if i==2:
                c.create_oval(19,y+12,31,y+24,outline=p[col],width=1.5)
                c.create_line(25,y+14,25,y+18,28,y+20,fill=p[col],width=1.5)
            else:self.txt(25,y+18,('⌂','◉','','↻','⚙','ⓘ')[i],15,col,True,'center')
            self.txt(41,y+18,name,12,col,active)
            self.zone(key,10,y,side-20,36,lambda e,b=nav:b.cget('command')())
        if h:
            if h.on('privacy'):
                self.btn('privacy',12,H-199,side-24,31,'Privado · ligado' if self.private else 'Privacidade',
                         lambda e:h.hide(),'soft' if self.private else 'control','accent' if self.private else 'ink')
            self.btn('tools',12,H-161,side-24,31,'Recursos  ▾',lambda e:self.popup(h.menu,e))
            self.btn('modes',12,H-124,side-24,31,'Modos  ▾',lambda e:self.popup(h.modes.menu,e))
            self.btn('utils',12,H-87,side-24,31,'Utilitários  ▾',lambda e:self.popup(h.account_tools.utilities,e))
        self.txt(15,H-25,'Windows · '+('escuro' if self.dark else 'claro'),11,'muted')
        self.txt(x,22,'Gerenciador de contas Roblox',12,'muted')
        self.btn('theme',W-357,8,83,29,'☀  Claro' if self.dark else '☾  Escuro',lambda e:self.option('novaDark',not self.dark))
        self.txt(W-258,22,'Interface',12,'muted',True)
        self.rect(W-193,5,177,34,'line')
        self.btn('nova',W-190,8,85,28,'Nova',lambda e:None,'accent','on')
        self.btn('classic',W-104,8,85,28,'Clássica',lambda e:self.switch(False),'line','muted')
        self.line(side,45,W,45)
        self.txt(x,71,'Contas',25,'ink',True)
        count=len(ui.rows)
        counts=[count]+[sum(state(r)==kind for r in ui.rows.values()) for kind in ('online','loading','error')]
        sub='Sincronizando…' if self.sync is None else display('{count} contas · {online} conectadas · sincronizado às ').format(count=count,online=counts[1])+time.strftime('%H:%M:%S',time.localtime(self.sync))
        if self.failure:sub='Falha de sincronização · F5 para tentar novamente'
        self.txt(x,94,sub,11,'error' if self.failure else 'muted',limit=width-155)
        self.btn('add',x+width-151,59,120,34,'+ Adicionar conta',lambda e:ui.manual_dialog(),'accent','on')
        self.btn('more',x+width-29,59,29,34,'▾',lambda e:self.popup(ui.add_menu,e),'accent','on')
        short=H<685
        mh=62 if short else 76
        cw=(width-30)/4
        for i,(name,col,desc,idx) in enumerate(zip(('Total','Conectadas','Aguardando','Com erro'),
                ('ink','online','loading','error'),('Todas as contas','Sessão ativa','Em andamento','Precisam de atenção'),(0,1,2,4))):
            l=x+i*(cw+10)
            self.rect(l,110,cw,mh,'surface',12,'line' if self.hover=='metric'+str(i) else 'surface')
            self.txt(l+12,126,name,12,'muted',True)
            self.txt(l+12,110+mh-20,counts[i] if self.sync else '—',26,col,True)
            if cw>150:self.txt(l+cw-9,110+mh-15,desc,10,'muted',False,'e',cw-57)
            self.zone('metric'+str(i),l,110,cw,mh,lambda e,i=idx:self.filter(i))
        y=120+mh
        graph=not prefs.get('novaCollapsed',False)
        gh=(100 if short else min(150,H*.174)) if graph else 36
        self.graph(x,y,width,gh,graph)
        y+=gh+10
        issues=len(h.account_tools.issues) if h else 0
        if issues:
            self.btn('issues',x,y,width,26,f'!   Precisa de atenção  ·  {issues}     ›',lambda e:h.account_tools.open_issues(),
                     mix(p['loading'],p['surface'],.87),'loading')
            y+=32
        sw=width-300
        self.rect(x,y,sw,34,'surface',8,'accent' if c.focus_get()==self.entry else 'line')
        c.create_oval(x+9,y+10,x+19,y+20,outline=p['muted'],width=1.5)
        self.line(x+18,y+19,x+23,y+24,'muted',2)
        self.entry.configure(bg=p['surface'],fg=p['ink'],insertbackground=p['ink'],font=(self.body,-round(13*s)),selectbackground=p['accent'],selectforeground=p['on'])
        self.entry.place(x=round((x+27)*s),y=round((y+5)*s),width=round((sw-53)*s),height=round(24*s))
        if not ui.search.get() and c.focus_get()!=self.entry:
            self.entry.place_forget()
            self.txt(x+28,y+17,'Buscar por nick ou ID',12,'muted',limit=sw-36)
        self.zone('search',x,y,sw,34,lambda e:self.search())
        if ui.search.get():self.btn('clear',x+sw-25,y+5,21,24,'×',lambda e:ui.search.set(''),'surface','muted',15)
        group='Grupos'
        if h and not self.private and h.active_group!='*':group=h.data['groups'].get(h.active_group,{}).get('name','Sem grupo')
        self.btn('groups',x+sw+8,y,83,34,group+' ▾',self.groups if h and not self.private else None,'surface')
        self.rect(x+width-201,y,201,34,'control')
        for i,m in enumerate(('Grade','Lista','Compacto')):
            self.btn(m,x+width-199+65*i,y+3,65,28,m,lambda e,v=m:self.change_view(v),
                     'surface' if self.mode==m else 'control','ink' if self.mode==m else 'muted',11,self.mode==m)
        y+=42
        left=x
        for title,index in FILTERS:
            bw=(width-25)*({'Todas':.105,'Conectadas':.19,'Desconectadas':.225,'Aguardando':.185,'Com erro':.145,'Favoritas':.15}[title])
            active=ui.deck.favorite_filter if index is None else not ui.deck.favorite_filter and ui.deck.chooser.current()==index
            self.btn(title,left,y,bw,28,title,lambda e,i=index:self.filter(i),'ink' if active else 'surface','bg' if active else 'muted',11,active,14)
            left+=bw+5
        y+=35
        self.keys=list(ui.table.get_children())
        self.selection=set(ui.table.selection())
        self.favorites=set(prefs.get('favoritesV1',[]))
        if self.mode=='Grade':
            order={k:i for i,k in enumerate(prefs.get('orderV1',[]))}
            self.keys.sort(key=lambda k:(k not in self.favorites,order.get(k,len(order))))
        if getattr(self,'prior',None)!=self.keys:self.offset=0
        self.prior=self.keys
        all_selected=bool(self.keys) and len(self.selection)==len(self.keys)
        self.btn('select',x,y,150,27,'✓  Desmarcar todas' if all_selected else '    Selecionar todas',
                 (lambda e:ui.table.selection_remove(ui.table.selection()) if all_selected else ui.select_all()) if self.keys else None,'bg')
        if not all_selected:self.rect(x+9,y+7,12,12,'surface',3,'muted')
        self.txt(x+159,y+14,display('{n} de {total}').format(n=len(self.selection),total=len(self.keys)),11,'muted')
        self.btn('remove',x+width-153,y,73,27,'Remover',(lambda e:ui.remove()) if self.selection else None,'surface','error')
        self.btn('details',x+width-74,y,74,27,'Detalhes',(lambda e:ui.connection_details()) if self.selection else None,'surface')
        self.accounts(x,y+34,width,H-y-62)
        self.panel(right,59,panel,H-73)
        msg=ui.status_message or ('Privacidade ativada' if self.private else '')
        if ui.removal_timer:self.btn('undo',x,H-26,148,23,'Desfazer remoção',lambda e:ui.undo_remove(),'soft','error')
        else:self.txt(x,H-14,msg,11,'muted',limit=width-220)
        if h and h.modes.monitor.get():self.btn('system',x+width-215,H-26,215,23,h.modes.footer.cget('text'),lambda e:h.modes.panel(),'bg','muted',11)
        if self.focus in self.boxes:
            a,b,r,t,_=self.boxes[self.focus]
            c.create_rectangle(a+1,b+1,r-1,t-1,outline=p['accent'],width=2)
        c.scale('all',0,0,s,s)
        if h:h.media.request()

    def change_view(self,mode):
        self.offset=0
        self.option('novaView',mode)

    def search(self):
        self.entry.place(x=30,y=30)
        self.entry.update_idletasks()
        self.entry.focus_set()
        self.schedule()


    def graph(self,x,y,w,h,expanded):
        self.rect(x,y,w,h,'surface',12)
        self.txt(x+15,y+18,'Contas conectadas ao longo do dia',12,'ink',True,limit=w-172)
        self.btn('graph',x+w-157,y+5,146,26,'Recolher gráfico' if expanded else 'Expandir gráfico',
                 lambda e:self.option('novaCollapsed',expanded),'soft','accent',11)
        base=19 if expanded else 16
        self.c.create_line(x+w-31,y+base,x+w-27,y+36-base-1,x+w-23,y+base,fill=self.p.get('detail', self.p['accent']),width=1.5)
        if not expanded:return
        now=datetime.now()
        points=[pt for pt in self.history if datetime.fromtimestamp(pt[0]).date()==now.date()]
        left=x+33
        bottom=y+h-23
        peak=max(2,max((v for _,v in points),default=0))
        peak+=peak%2
        for i in range(3):
            yy=bottom-i*(h-61)/2
            self.line(left,yy,x+w-16,yy)
            self.txt(left-9,yy,int(i*peak/2),10,'muted',False,'e')
        if not points:return
        start=points[0][0]
        span=max(60,points[-1][0]-start)
        coords=[]
        for ts,v in points:
            coords.extend([left+(ts-start)*(w-54)/span,bottom-v*(h-61)/peak])
        if len(coords)>2:self.c.create_line(*coords,fill=self.p.get('detail', self.p['accent']),width=2)
        for i in range(0,len(points),max(1,ceil(len(points)/9))):
            xx,yy=coords[2*i:2*i+2]
            self.c.create_oval(xx-3,yy-3,xx+3,yy+3,fill=self.p['accent'],outline='')
        if len(points)==1:self.txt(x+w/2,bottom-12,'Coletando amostras…',11,'muted',False,'center')
        for i in range(5 if len(points)>1 else 1):
            self.txt(left+i*(w-54)/4,bottom+13,time.strftime('%H:%M',time.localtime(start+span*i/4)),10,'muted',False,'center')

    def accounts(self,x,y,w,h):
        c=self.c
        p=self.p
        self.visible=set()
        grid=self.mode=='Grade'
        available=max(1,h-(10 if grid else 36))
        ideal=100 if grid else 34 if self.mode=='Compacto' else 39 if h<220 else 46
        per_page=max(1,int(available/ideal))
        self.step=step=min(ideal+5,int(available/per_page))
        cols=max(1,int(w//235)) if grid else 1
        self.rect(x,y,w,h,'surface',12)
        if not grid:
            for v,pos in [('CONTA',.105),('ESTADO',.34),('SINAL',.64),('FAVORITA',.86)]:
                self.txt(x+w*pos,y+16,v,10,'muted',True)
            self.line(x+10,y+30,x+w-10,y+30)
        self.top=top=y+(6 if grid else 32)
        self.height=height=max(1,y+h-top-4)
        total=ceil(len(self.keys)/cols)*step
        self.maximum=max(0,total-max(1,int(height//step))*step)
        self.offset=min(round(self.offset/step)*step,self.maximum)
        if not self.keys:
            text='Falha ao carregar · F5 para tentar novamente' if self.failure else 'Carregando contas…' if not self.sync else 'Nenhuma conta encontrada' if self.ui.rows else 'Adicione a primeira conta'
            self.txt(x+w/2,top+height/2,text,14,'muted',True,'center')
            return
        first=int(self.offset//step)
        # Render only the viewport. Fit partial rows inside its bounds.
        cell=(w-12)/cols
        for i in range(first*cols,min(len(self.keys),(first+ceil(height/step)+1)*cols)):
            key=self.keys[i]
            ty=top+i//cols*step-self.offset
            if (ty+step>top+height+1 and ty>top) or ty<top-1:continue
            self.visible.add(key)
            row=self.ui.rows[key]
            l=x+5+i%cols*cell
            cy=ty+step/2
            selected=key in self.selection
            fill='soft' if selected else 'control' if self.hover=='row:'+key else 'surface'
            self.rect(l,ty,cell-3,step-3,fill,8,'line' if grid and not selected else fill)
            self.zone('row:'+key,l,ty,cell-3,step-3,lambda e,k=key:self.select(k,e))
            name=self.h.name(row) if self.h else row['username']
            if self.h and self.h.on('notes') and not self.private:name=self.h.data['notes'].get(key,{}).get('alias') or name
            ident='••••' if self.private else key
            ay=ty+min(27,step*.30) if grid else cy-1
            self.rect(l+7,ay-7,14,14,'accent' if selected else 'surface',3,'accent' if selected else 'offline')
            if selected:self.txt(l+14,ay,'✓',11,'on',True,'center')
            self.zone('check:'+key,l,ay-13,28,26,lambda e,k=key:self.select(k,e,True))
            self.face(l+43,ay,24 if self.mode=='Compacto' else 30,key)
            self.txt(l+65,ay if self.mode=='Compacto' else ay-7,name,12,'ink',True,limit=cell-111 if grid else w*.34-75,raw=True)
            if self.mode!='Compacto':self.txt(l+65,ay+9,'ID '+ident,10,'muted',limit=cell-106 if grid else w*.34-71)
            self.badge(l+12 if grid else x+w*.34,ty+step-26 if grid else cy-1,key)
            self.bars(l+cell-48 if grid else x+w*.64,ty+step-26 if grid else cy-1,row)
            fx=l+cell-24 if grid else x+w*.90
            self.txt(fx,ay,'★' if key in self.favorites else '☆',21,'star' if key in self.favorites else 'muted',False,'center')
            self.zone('star:'+key,fx-16,ay-15,32,30,lambda e,k=key:self.favorite(k))
            if not grid:self.line(l+5,ty+step-1,l+cell-9,ty+step-1)
        if self.maximum:
            thumb=max(16,height*height/total)
            self.rect(x+w-7,top+(height-thumb)*self.offset/self.maximum,5,thumb,'offline',2)
            self.zone('scroll',x+w-12,top,12,height,self.motion)

    def panel(self,x,y,w,h):
        ui=self.ui
        p=self.p
        self.rect(x,y,w,h,'surface',14)
        a=x+18
        mid=x+w/2
        span=w-36
        if not self.selection:
            yy=y+h*.33
            self.c.create_oval(mid-54,yy-54,mid+54,yy+54,fill=p['soft'],outline='')
            self.c.create_oval(mid-17,yy-36,mid+17,yy-2,fill=p['accent'],outline='')
            self.rect(mid-34,yy+4,68,34,'accent',16)
            self.txt(mid,yy+86,'Nenhuma conta selecionada',17,'ink',True,'center',span)
            self.txt(mid,yy+116,'Selecione uma conta para ver detalhes',12,'muted',False,'center',span)
            self.txt(mid,yy+134,'e acompanhar o Heartbeat.',12,'muted',False,'center')
            self.btn('emptyAdd',a,yy+163,span,34,'Adicionar conta',lambda e:ui.manual_dialog(),'soft','accent')
            self.btn('emptySelect',a,yy+205,span,32,'Selecionar todas',(lambda e:ui.select_all()) if self.keys else None)
            self.btn('emptyDetails',a,yy+245,span,30,'Detalhes',None)
            return
        one=len(self.selection)==1
        if one:
            key=next(iter(self.selection))
            if key not in ui.rows:return
            row=ui.rows[key]
            self.face(a+33,y+53,64,key,True)
            self.txt(a+80,y+31,self.h.name(row) if self.h else row['username'],19,'ink',True,limit=span-80,raw=True)
            self.txt(a+80,y+54,'ID '+('••••' if self.private else key),12,'muted')
            self.badge(a+80,y+81,key)
            self.line(a,y+107,a+span,y+107)
            place=ui.place.get() or '—'
            if not self.private:
                self.zone('destination',a,y+112,span*.49,48,lambda e:self.edit_place())
                self.txt(a+54,y+127,'editar',10,'accent')
            self.zone('signal',a+span*.52,y+112,span*.48,48,lambda e:ui.notice.config(text='Sinal = tempo desde o último Heartbeat. 4 barras até 5 s, 3 até 10 s, 2 até 15 s e 1 abaixo de 20 s.'))
            n=strength(row)
            signal=['Sem sinal','Fraco','Fraco','Bom','Forte'][n]
            age=row.get('age')
            values=[('Place ID','••••' if self.private else str(place)),('Sinal',signal+f' · {n}/4'),
                    ('Heartbeat','—' if age is None else f'há {age} s'),('Tempo online',elapsed(row.get('connected')))]
            for i,(name,value) in enumerate(values):
                xx=a+(i%2)*span*.52
                yy=y+127+(i//2)*50
                self.txt(xx,yy,name,11,'muted',True)
                self.txt(xx,yy+20,value,15,'ink',True,limit=span*.47)
        else:
            self.txt(mid,y+82,display('{count} contas selecionadas').format(count=len(self.selection)),19,'ink',True,'center',span)
            self.txt(mid,y+115,'As ações valem para toda a seleção.',12,'muted',False,'center',span)
            if not self.private:self.btn('destination',a,y+143,span,32,'Place ID · '+(ui.place.get() or 'Definir'),lambda e:self.edit_place())
        self.line(a,y+219,a+span,y+219)
        self.txt(a,y+236,'Ações',12,'muted',True)
        value=ui.place.get().strip()
        ready=value.isascii() and value.isdigit() and len(value)<=16 and int(value)>0
        if not ready:self.txt(a+span,y+236,'Defina o Place ID',11,'error',True,'e')
        self.btn('launch',a,y+250,span,38,'Entrar no jogo',(lambda e:ui.launch()) if ready and not ui.pending else None,'accent','on')
        self.btn('reconnect',a,y+296,span/2-4,34,'Reconectar',(lambda e:ui.action('/reconnect')) if ready and not ui.pending else None)
        self.btn('profile',mid+4,y+296,span/2-4,34,'Perfil / reconexão',lambda e:ui.toggle_controls(),'control','ink',11)
        if one:
            self.txt(a,y+353,'Heartbeat · últimos 60 s',11,'muted',True)
            self.btn('hb',x+w-98,y+341,80,24,'Heartbeat',lambda e:ui.heartbeat(),'soft','accent',10)
            base=y+min(h-90,440)
            self.line(a,base,a+span,base)
            now=int(time.time())
            buckets=[[] for _ in range(20)]
            for ts,n in self.signals.get(key,()):
                if 0<=now-ts<60:buckets[19-(now-ts)//3].append(n)
            for i,values in enumerate(buckets):
                if not any(values):continue
                level=sum(values)/len(values)
                bh=max(4,(base-y-370)*level/4)
                self.rect(a+i*span/20+2,base-bh,span/20-5,bh,'online' if level>=2.5 else 'loading',4)
            if not any(any(values) for values in buckets):self.txt(mid,(base+y+370)/2,'Sem sinal recente',11,'muted',False,'center')
        self.line(a,y+h-78,a+span,y+h-78)
        self.txt(a,y+h-61,'Zona de remoção',11,'error',True)
        self.btn('delete',a,y+h-48,span,33,'Remover conta' if one else 'Remover selecionadas',
                 lambda e:ui.remove(),mix(p['surface'],p['error'],.14),'error')
