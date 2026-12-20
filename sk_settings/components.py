"""Componentes Tkinter reutilizáveis; nenhuma dependência de imagens."""
import math
import tkinter as tk
from tkinter import ttk
from .themes import blend, THEMES
from ui_text import display

def rounded(c,x1,y1,x2,y2,r,**kw):
    r=max(0,min(r,(x2-x1)/2,(y2-y1)/2))
    if r < 1: return c.create_rectangle(x1,y1,x2,y2,**kw)
    points=[]
    for cx,cy,a in ((x2-r,y1+r,-90),(x2-r,y2-r,0),(x1+r,y2-r,90),(x1+r,y1+r,180)):
        for step in range(9):
            angle=math.radians(a+step*90/8)
            points.extend((cx+r*math.cos(angle),cy+r*math.sin(angle)))
    return c.create_polygon(points,**kw)

class Metrics:
    def __init__(self,scale=1,font_factor=1):
        self.scale=scale
        self.font_factor=font_factor
    def p(self,n): return max(1,round(n*self.scale)) if n else 0
    def font(self,size=12,weight='normal',slant='roman'):
        return ('Segoe UI',-max(8,round(size*self.scale*self.font_factor)),weight,slant)

def icon(c,name,x,y,size,color):
    """Pequenos pictogramas em traço, todos desenhados com a cor do tema."""
    u=size/24
    def pts(v): return [((x if i%2==0 else y)+q*u) for i,q in enumerate(v)]
    def line(*v): c.create_line(*pts(v),fill=color,width=max(1,u*1.7),capstyle='round',joinstyle='round')
    def oval(*v): c.create_oval(*pts(v),outline=color,width=max(1,u*1.7))
    def rect(*v): c.create_rectangle(*pts(v),outline=color,width=max(1,u*1.7))
    def arc(box,start,extent): c.create_arc(*pts(box),start=start,extent=extent,style='arc',outline=color,width=max(1,u*1.7))
    if name=='home':
        line(3,11,12,3,21,11);line(5,10,5,21,10,21,10,15,14,15,14,21,19,21,19,10)
    elif name=='roblox':
        c.create_polygon(*pts([7,2,22,7,17,22,2,17]),fill=color)
        # o furo usa o fundo do canvas para manter o desenho vetorial
        c.create_polygon(*pts([10,9,15,10,14,15,9,14]),fill=c.cget('background'))
    elif name in ('window','screen'):
        rect(3,4,21,17); line(3,8,21,8) if name=='window' else line(8,21,16,21,12,21,12,17)
    elif name=='sliders':
        for y0,x0 in ((5,8),(12,16),(19,10)):
            line(3,y0,x0-2,y0); line(x0+2,y0,21,y0);oval(x0-2,y0-2,x0+2,y0+2)
    elif name=='bell':
        line(4,17,6,14,6,9,8,5,12,3,16,5,18,9,18,14,20,17,4,17);arc((9,17,15,23),180,180)
    elif name=='refresh':
        arc((3,3,21,21),30,155);arc((3,3,21,21),210,155);line(17,2,21,7,15,7);line(7,22,3,17,9,17)
    elif name=='shield':
        line(12,2,21,6,19,15,15,20,12,22,9,20,5,15,3,6,12,2);line(8,12,11,15,16,9)
    elif name=='wifi':
        for box in ((1,4,23,23),(5,8,19,21),(9,12,15,19)):arc(box,40,100)
        oval(11,18,13,20)
    elif name=='play':
        line(7,3,21,12,7,21,7,3)
    elif name=='database':
        oval(3,3,21,9);line(3,6,3,18);line(21,6,21,18);arc((3,9,21,15),180,180);arc((3,15,21,21),180,180)
    elif name=='lock':
        arc((7,2,17,13),0,180);line(7,7,7,11);line(17,7,17,11);rect(4,11,20,22);line(12,15,12,18)
    elif name=='search':
        oval(3,3,15,15);line(14,14,21,21)
    elif name=='check':
        oval(2,2,22,22);line(7,12,10,15,17,8)
    elif name=='palette':
        arc((3,3,21,21),0,300);line(14,20,14,15,19,15,21,12)
        for i,j in ((7,8),(12,6),(17,9),(6,12)): oval(i,j,i+1.5,j+1.5)
    elif name=='heartbeat':
        line(1,12,6,12,9,4,13,20,16,12,23,12)
    elif name=='file':
        line(6,3,15,3,20,8,20,21,6,21,6,3);line(15,3,15,8,20,8);line(9,12,17,12);line(9,16,17,16)
    elif name=='discord':
        line(3,17,5,7,9,5,15,5,19,7,21,17,16,20,14,17,10,17,8,20,3,17);oval(7,10,10,13);oval(14,10,17,13)
    else:
        oval(4,4,20,20);line(12,8,12,13);line(12,17,12,17.4)

class Icon(tk.Canvas):
    def __init__(self,parent,theme,m,name,size=24,bg=None,color=None):
        super().__init__(parent,width=m.p(size),height=m.p(size),background=bg or parent.cget('bg'),
                         highlightthickness=0,bd=0)
        icon(self,name,0,0,m.p(size),color or theme.secondary)

class Card(tk.Canvas):
    """Fundo arredondado com frame interior: layout Tk normal e altura dinâmica."""
    def __init__(self,parent,theme,m,title='',description='',glyph='',radius=13,padding=16):
        self.t,self.m=theme,m
        self.pad=m.p(padding); self.radius=m.p(radius)
        super().__init__(parent,bg=parent.cget('bg'),bd=0,highlightthickness=0,height=m.p(60))
        self.body=tk.Frame(self,bg=theme.surface)
        self.item=self.create_window(self.pad,self.pad,anchor='nw',window=self.body)
        self.bind('<Configure>',self._resize)
        self.body.bind('<Configure>',self._body_resize)
        self.after_idle(self._body_resize)
        if title:
            header=tk.Frame(self.body,bg=theme.surface);header.pack(fill='x',pady=(0,m.p(8)))
            if glyph: Icon(header,theme,m,glyph,25).pack(side='left',anchor='n',padx=(0,m.p(10)))
            stack=tk.Frame(header,bg=theme.surface);stack.pack(side='left',fill='x',expand=True)
            wrapped(stack,title,theme,m,18,'bold').pack(fill='x')
            if description: wrapped(stack,description,theme,m,11,muted=True).pack(fill='x',anchor='w',pady=(m.p(2),0))
    def _resize(self,event=None):
        width=max(1,self.winfo_width()-2*self.pad)
        self.itemconfigure(self.item,width=width)
        self._draw()
    def _body_resize(self,event=None):
        h=self.body.winfo_reqheight()+2*self.pad
        h=max(h,getattr(self,'min_card_height',0))
        if int(float(self.cget('height'))) != h: self.configure(height=h)
        self._draw()
    def _draw(self):
        self.delete('card')
        w,h=self.winfo_width(),self.winfo_height()
        if w<4 or h<4:return
        rounded(self,1,1,w-2,h-2,self.radius,fill=self.t.surface,outline=self.t.border,width=1,tags='card')
        self.tag_lower('card')

def label(parent,text,t,m,size=12,weight='normal',muted=False,**kw):
    return tk.Label(parent,text=text,font=m.font(size,weight),bg=parent.cget('bg'),
                    fg=t.muted if muted else t.text,anchor='w',justify='left',**kw)

def wrapped(parent,text,t,m,size=11,weight='normal',muted=False):
    w=label(parent,text,t,m,size,weight,muted,wraplength=m.p(270))
    def resize(event):
        width=max(m.p(45),event.width-2)
        if int(w.cget('wraplength')) != width:w.configure(wraplength=width)
    w.bind('<Configure>',resize)
    return w

class Toggle(tk.Canvas):
    def __init__(self,parent,t,m,var,command=None,animate=None):
        self.t,self.m,self.var,self.command=t,m,var,command
        self.animate=animate or (lambda:False)
        self.hover=self.focused=False;self.job=None
        self.position=float(bool(var.get()))
        super().__init__(parent,bg=parent.cget('bg'),highlightthickness=0,bd=0,takefocus=1,
                         width=m.p(42),height=m.p(26),cursor='hand2')
        self.trace=var.trace_add('write',self.changed)
        self.bind('<Destroy>',self.cleanup,add='+')
        self.bind('<Configure>',self.draw)
        self.bind('<Button-1>',self.invoke);self.bind('<space>',self.invoke);self.bind('<Return>',self.invoke)
        self.bind('<FocusIn>',lambda e:self.state('focused',True))
        self.bind('<FocusOut>',lambda e:self.state('focused',False))
        self.bind('<Enter>',lambda e:self.state('hover',True));self.bind('<Leave>',lambda e:self.state('hover',False))
    def cleanup(self,e):
        if e.widget is self:
            try:self.var.trace_remove('write',self.trace)
            except tk.TclError:pass
            if self.job:
                try:self.after_cancel(self.job)
                except tk.TclError:pass
    def state(self,k,v):setattr(self,k,v);self.draw()
    def invoke(self,e=None):
        if getattr(self,'disabled',False):return 'break'
        self.focus_set();self.var.set(not self.var.get())
        if self.command:self.command()
        return 'break'
    def changed(self,*_):
        target=float(bool(self.var.get()))
        if self.job:self.after_cancel(self.job);self.job=None
        duration=self.animate()
        if not duration:self.position=target;self.draw();return
        start=self.position
        def tick(n=1):
            self.position=start+(target-start)*(1-(1-n/10)**2);self.draw()
            self.job=self.after(max(1,round(duration/10)),lambda:tick(n+1)) if n<10 else None
        tick()
    def draw(self,e=None):
        self.delete('all');m,t=self.m,self.t
        w,h=self.winfo_width(),self.winfo_height()
        if w<4:return
        if self.focused:rounded(self,1,1,w-1,h-1,m.p(12),fill='',outline=t.secondary,width=m.p(2))
        x0,x1,y0,y1=m.p(3),w-m.p(3),m.p(4),h-m.p(4)
        rounded(self,x0,y0,x1,y1,(y1-y0)/2,fill=blend(t.off,t.accent,self.position),outline='')
        r=(y1-y0)/2-m.p(2); cx=x0+(y1-y0)/2+(x1-x0-(y1-y0))*self.position;cy=h/2
        self.create_oval(cx-r,cy-r,cx+r,cy+r,fill=t.muted if getattr(self,'disabled',False) else t.knob,outline='')

class SettingRow(tk.Frame):
    def __init__(self,parent,t,m,title,description='',glyph='',separator=True):
        super().__init__(parent,bg=t.surface)
        self.t,self.m=t,m
        if separator:tk.Frame(self,bg=t.border,height=1).pack(fill='x')
        self.line=tk.Frame(self,bg=t.surface);self.line.pack(fill='x',pady=m.p(5))
        if glyph:Icon(self.line,t,m,glyph,23).pack(side='left',padx=(0,m.p(9)),anchor='n')
        self.control=tk.Frame(self.line,bg=t.surface);self.control.pack(side='right',padx=(m.p(8),0),anchor='center')
        self.copy=tk.Frame(self.line,bg=t.surface);self.copy.pack(side='left',fill='x',expand=True)
        self.title=wrapped(self.copy,title,t,m,12,'bold');self.title.pack(fill='x')
        self.desc=None
        if description:self.desc=wrapped(self.copy,description,t,m,11,muted=True);self.desc.pack(fill='x',pady=(m.p(2),0))
    def highlight(self,on=True):
        color=self.t.selected if on else self.t.surface
        for w in (self,self.line,self.control,self.copy,self.title,self.desc):
            if w is not None:w.configure(bg=color)

class ToggleRow(SettingRow):
    def __init__(self,parent,t,m,title,description,var,command=None,glyph='',animate=None,separator=True):
        super().__init__(parent,t,m,title,description,glyph,separator)
        self.toggle=Toggle(self.control,t,m,var,command,animate);self.toggle.pack()
        def click(e):return self.toggle.invoke(e)
        for w in (self,self.line,self.copy,self.title,self.desc,*self.line.winfo_children()):
            if w is not None and w is not self.control:
                w.bind('<Button-1>',click,add='+');w.configure(cursor='hand2')

class SearchBox(tk.Canvas):
    def __init__(self,parent,t,m,variable,on_change):
        self.t,self.m,self.var=t,m,variable
        super().__init__(parent,bg=parent.cget('bg'),highlightthickness=0,bd=0,width=m.p(250),height=m.p(40))
        self.focused=False
        self.entry=tk.Entry(self,textvariable=variable,bd=0,relief='flat',bg=t.field,fg=t.text,
                            insertbackground=t.text,selectbackground=t.accent,selectforeground=t.on_accent,font=m.font(12))
        self.entry_id=self.create_window(m.p(32),m.p(20),anchor='w',window=self.entry)
        self.trace=variable.trace_add('write',lambda *_:(self.redraw(),on_change()))
        self.bind('<Destroy>',self.cleanup,add='+')
        self.bind('<Configure>',self.redraw)
        self.entry.bind('<FocusIn>',lambda e:self.change_focus(True));self.entry.bind('<FocusOut>',lambda e:self.change_focus(False))
        self.bind('<Button-1>',self.click);self.entry.bind('<Escape>',lambda e:variable.set(''))
        self.tag_bind('placeholder','<Button-1>',lambda e:self.focus())
    def cleanup(self,e):
        if e.widget is self:
            try:self.var.trace_remove('write',self.trace)
            except tk.TclError:pass
    def click(self,e):
        if self.var.get() and e.x>self.winfo_width()-self.m.p(75) and e.x<self.winfo_width()-self.m.p(50):self.var.set('')
        self.focus()
    def focus(self):
        self.focused=True;self.redraw();self.entry.focus_set();return 'break'
    def change_focus(self,v):self.focused=v;self.redraw()
    def redraw(self,e=None):
        self.delete('drawn');self.delete('placeholder');self.delete('search_icon')
        t,m=self.t,self.m; w,h=self.winfo_width(),self.winfo_height()
        if w<8:return
        rounded(self,1,1,w-1,h-1,m.p(9),fill=t.field,outline=t.secondary if self.focused else t.border,width=m.p(2) if self.focused else 1,tags='drawn')
        self.tag_lower('drawn')
        before=set(self.find_all());icon(self,'search',m.p(10),m.p(11),m.p(18),t.muted)
        for item in set(self.find_all())-before:self.addtag_withtag('search_icon',item)
        self.itemconfigure(self.entry_id,width=max(1,w-m.p(111 if self.var.get() else 89)))
        self.coords(self.entry_id,m.p(32),h/2)
        if not self.var.get() and not self.focused:
            self.itemconfigure(self.entry_id,state='hidden')
            self.create_text(m.p(32),h/2,anchor='w',text=display('Buscar configurações…'),fill=t.muted,font=m.font(11),tags='placeholder')
        else:self.itemconfigure(self.entry_id,state='normal')
        if self.var.get():self.create_text(w-m.p(64),h/2,text='×',fill=t.muted,font=m.font(18),tags='drawn')
        rounded(self,w-m.p(49),m.p(9),w-m.p(7),h-m.p(9),m.p(5),fill=t.selected,outline=t.border,tags='drawn')
        self.create_text(w-m.p(28),h/2,text='Ctrl+F',fill=t.muted,font=m.font(10),tags='drawn')

class SideMenu(tk.Frame):
    ITEMS=(('Geral','home'),('Roblox','roblox'),('Aparência','palette'),('Avançado','sliders'))
    def __init__(self,parent,t,m,active,choose):
        super().__init__(parent,bg=t.sidebar,width=m.p(172))
        self.pack_propagate(False)
        logo=tk.Canvas(self,bg=t.sidebar,highlightthickness=0,height=m.p(88));logo.pack(fill='x',padx=m.p(12),pady=(m.p(16),0))
        logo.create_text(m.p(62),m.p(33),text='SK',font=m.font(42,'bold','italic'),fill=t.secondary)
        logo.create_arc(m.p(21),m.p(9),m.p(111),m.p(56),start=40,extent=112,style='arc',outline=t.accent,width=m.p(3))
        logo.create_text(m.p(62),m.p(67),text='SK REJOIN',font=m.font(13,'bold'),fill=t.text)
        wrapped(self,display('Configurações'),t,m,17,'bold').pack(fill='x',padx=m.p(12),pady=(m.p(6),m.p(14)))
        self.active=active
        self.buttons={}
        for tab,glyph in self.ITEMS:
            c=tk.Canvas(self,bg=t.sidebar,bd=0,highlightthickness=0,height=m.p(40),takefocus=1,cursor='hand2')
            c.pack(fill='x',padx=m.p(9),pady=(0,m.p(5))); self.buttons[tab]=c
            def draw(e=None,c=c,tab=tab,glyph=glyph):
                c.delete('all');w,h=c.winfo_width(),c.winfo_height()
                selected=tab==self.active
                focused=c==c.focus_get();hover=getattr(c,'hot',False)
                if selected or hover or focused:rounded(c,1,1,w-1,h-1,m.p(9),fill=t.selected,outline=t.secondary if focused else '',width=m.p(2))
                if selected:rounded(c,1,m.p(4),m.p(5),h-m.p(4),m.p(2),fill=t.accent,outline='')
                icon(c,glyph,m.p(14),m.p(10),m.p(20),t.secondary if selected else t.muted)
                c.create_text(m.p(44),h/2,anchor='w',text=display(tab),font=m.font(13,'bold' if selected else 'normal'),fill=t.text)
            def hover(value,c=c,draw=draw):c.hot=value;draw()
            c.redraw=draw
            c.bind('<Configure>',draw);c.bind('<FocusIn>',draw);c.bind('<FocusOut>',draw)
            c.bind('<Enter>',lambda e,hover=hover:hover(True));c.bind('<Leave>',lambda e,hover=hover:hover(False))
            for event in ('<Button-1>','<Return>','<space>'):c.bind(event,lambda e,tab=tab:choose(tab))
        decor=tk.Canvas(self,bg=t.sidebar,height=m.p(110),highlightthickness=0)
        decor.pack(side='bottom',fill='x')
        def waves(e):
            decor.delete('all');w,h=e.width,e.height
            decor.create_polygon(0,h*.38,w*.3,h*.26,w*.66,h*.75,w,h*.37,w,h,0,h,smooth=True,fill=blend(t.sidebar,t.accent,.12),outline='')
            decor.create_line(0,h*.38,w*.3,h*.26,w*.66,h*.75,w,h*.37,smooth=True,fill=blend(t.sidebar,t.accent,.55),width=m.p(1))
        decor.bind('<Configure>',waves)

class ThemeTile(tk.Canvas):
    def __init__(self,parent,t,m,name,selected,command):
        self.t,self.m,self.name,self.selected,self.command=t,m,name,selected,command
        super().__init__(parent,bg=parent.cget('bg'),bd=0,highlightthickness=0,height=m.p(84+max(0,m.font_factor-1)*28),width=m.p(100),takefocus=1,cursor='hand2')
        self.bind('<Configure>',self.draw);self.bind('<FocusIn>',self.draw);self.bind('<FocusOut>',self.draw)
        for ev in ('<Button-1>','<space>','<Return>'):self.bind(ev,lambda e:self.command(self.name))
    def draw(self,e=None):
        self.delete('all');t,m=self.t,self.m;preview=THEMES[self.name];w,h=self.winfo_width(),self.winfo_height()
        if w<8:return
        rounded(self,1,1,w-1,h-1,m.p(9),fill=t.selected if self.selected else t.surface,outline=t.secondary if self.selected or self.focus_get()==self else t.border,width=m.p(2) if self.selected else 1)
        x0,y0,x1,y1=m.p(8),m.p(7),w-m.p(8),h-m.p(25)
        rounded(self,x0,y0,x1,y1,m.p(5),fill=preview.bg,outline=preview.border)
        for i in range(3):
            x=x0+m.p(5+i*6);self.create_oval(x,y0+m.p(4),x+m.p(4),y0+m.p(8),fill=preview.accent,outline='')
        for i in range(3):
            y=y0+m.p(14+i*9);rounded(self,x0+m.p(4),y,x0+(x1-x0)*.30,y+m.p(5),m.p(2),fill=preview.selected,outline='')
        rounded(self,x0+(x1-x0)*.37,y0+m.p(14),x1-m.p(4),y1-m.p(12),m.p(3),fill=preview.accent,outline='')
        self.create_text(w/2,h-m.p(13),text=('✓ ' if self.selected else '')+self.name,fill=t.text,font=m.font(11),width=w-m.p(6))
