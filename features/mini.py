import tkinter as tk
from ui_refinement import semantic_state

def show(h):
    if not h.on('mini') or h.locked:return
    if getattr(h,'floating',None) and h.floating.winfo_exists():
        h.floating.lift()
        return
    w=h.floating=tk.Toplevel(h.root)
    w.title('SK Rejoin • Mini')
    w.attributes('-topmost',True)
    p=h.ui.palette
    w.configure(bg=p['surface'])
    width=int(260*h.ui.ui_scale)
    x,y=h.options.get('position',[40,40])
    x=max(0,min(x,w.winfo_screenwidth()-width-16))
    y=max(0,min(y,w.winfo_screenheight()-400))
    w.geometry(f'+{x}+{y}')
    label=tk.Label(w,font=('Segoe UI',10,'bold'),fg=p['accent'],bg=p['surface'],pady=6)
    label.pack(fill='x')
    box=tk.Listbox(w,height=8,width=32,bg=p['surface'],fg=p['text'],relief='flat')
    scroll=tk.Scrollbar(w,command=box.yview)
    box.configure(yscrollcommand=scroll.set)
    box.pack(fill='both',expand=True)
    def update():
        if not w.winfo_exists() or not h.on('mini') or h.locked:
            if w.winfo_exists():w.destroy()
            return
        if w.winfo_viewable():
            rows=list(h.ui.rows.values())
            states=[semantic_state(r) for r in rows]
            label.config(text='✓ %s     … %s     ! %s'%(states.count('online'),states.count('loading'),states.count('error')))
            pos=box.yview()[0]
            box.delete(0,'end')
            for r,state in zip(rows,states):
                box.insert('end','●  '+h.name(r))
                box.itemconfig('end',fg=p[{'online':'success','error':'error','loading':'warning'}.get(state,'muted')])
            box.yview_moveto(pos)
        w.after(1000,update)
    def reveal():
        h.root.deiconify()
        h.root.lift()
    for title,fn in [('Reconectar com erro',lambda:h.action('Reconectar',[int(k) for k,r in h.ui.rows.items() if semantic_state(r)=='error'])),
                     ('Pausar tudo',lambda:h.action('Pausar',list(map(int,h.ui.rows)))),
                     ('Retomar tudo',lambda:h.action('Retomar',list(map(int,h.ui.rows)))),('Abrir painel',reveal)]:
        h.button(w,title,fn).pack(fill='x',padx=6,pady=2)
    h.button(w,'Modos ▾',lambda:h.modes.menu.tk_popup(w.winfo_rootx(),w.winfo_rooty())).pack(fill='x',padx=6,pady=2)
    def opacity(v):
        h.options['opacity']=int(v)
        w.attributes('-alpha',int(v)/100)
    slider=tk.Scale(w,from_=60,to=100,orient='horizontal',command=opacity,bg=p['surface'],fg=p['text'])
    slider.set(h.options.get('opacity',100))
    slider.pack(fill='x')
    def remember(e):
        if e.widget is w:
            h.options['position']=[w.winfo_x(),w.winfo_y()]
            h.save()
    w.bind('<Destroy>',remember,add='+')
    update()
