import tkinter as tk
from tkinter import ttk

def toggle(h,automatic=False):
    ui=h.ui
    panel=ui.compact_panel
    area=panel.master
    if not automatic:
        h.options['collapsed']=not h.options.get('collapsed',False)
        h.save()
    hidden=h.on('panel') and (h.options.get('collapsed',False) or area.winfo_width()<1000)
    if getattr(h,'hidden',None)==hidden:return
    h.hidden=hidden
    if getattr(h,'panel_timer',None):h.root.after_cancel(h.panel_timer)
    width=h.panel_width
    if not hidden:panel.grid()
    def step(i):
        h.panel_timer=None
        f=i/10
        panel.configure(width=max(1,round(width*((1-f)**3 if hidden else 1-(1-f)**3))))
        if i<10:h.panel_timer=h.root.after(15,step,i+1)
        elif hidden:panel.grid_remove()
    step(0 if ui.ui_prefs.get('effectsEnabled',True) else 10)

def splash(root,palette,version,animate):
    w=tk.Toplevel(root)
    w.overrideredirect(True)
    w.geometry(f"320x144+{max(0,(root.winfo_screenwidth()-320)//2)}+{max(0,(root.winfo_screenheight()-144)//2)}")
    c=tk.Canvas(w,bg=palette['bg'],height=134,highlightthickness=0)
    c.pack(fill='both',expand=True)
    from ui_brand import icon
    logo=icon(root,'header',min(78,56*root.winfo_fpixels('1i')/96))
    if logo:c.create_image(160,46,image=logo)
    else:c.create_text(160,46,text='SK',fill=palette['accent'],font=('Segoe UI',32,'bold italic'))
    c.create_text(160,101,text='SK Rejoin   '+version,fill=palette['text'],font=('Segoe UI',13))
    bar=ttk.Progressbar(w,mode='indeterminate')
    bar.pack(fill='x')
    if animate:bar.start(16)
    return w
