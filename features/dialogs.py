import tkinter as tk
from tkinter import messagebox

class ConfirmDialog:
    def __init__(self,ui,title,message,button='Confirmar',danger=True,info=False,error=False,optional=None):
        self.result=False
        self.window=None
        try:
            p=ui.palette
            parent=ui.root
            w=self.window=tk.Toplevel(parent,bg=p['surface'])
            w.title(title)
            w.transient(parent)
            ui.bind_open_fade(w)
            if title=='Sobre o SK Rejoin':
                from ui_brand import icon
                logo=icon(parent,'sk-rejoin',72*ui.ui_scale)
                if logo:tk.Label(w,image=logo,bg=p['surface']).pack(pady=(20,0))
            tk.Label(w,text=message,font=('Segoe UI',10),bg=p['surface'],fg=p['text'],
                     justify='left',wraplength=int(390*ui.ui_scale)).pack(padx=22,pady=20)
            def end(value):
                self.result=value
                if optional and not danger and value and skip.get():optional()
                w.destroy()
            skip=tk.BooleanVar(w,False)
            if optional and not danger:
                tk.Checkbutton(w,text='Não perguntar novamente',variable=skip,bg=p['surface'],fg=p['text'],selectcolor=p['field']).pack()
            bar=tk.Frame(w,bg=p['surface'])
            bar.pack(padx=18,pady=16)
            def add(text,fn,bg,fg):
                b=tk.Button(bar,text=text,command=fn,bg=bg,fg=fg,padx=12,pady=6,relief='flat')
                b.pack(side='left',padx=5)
                return b
            if error:add('Copiar detalhes',lambda:(w.clipboard_clear(),w.clipboard_append(message)),p['button'],p['text'])
            if not info:cancel=add('Cancelar',lambda:end(False),p['button'],p['text'])
            yes=add(button,lambda:end(True),'#B4233B' if danger else p['primary'],'white' if danger else p['primary_text'])
            w.bind('<Escape>',lambda e:end(False))
            w.bind('<Return>',lambda e:w.focus_get().invoke() if isinstance(w.focus_get(),tk.Button) else None)
            w.update_idletasks()
            x=parent.winfo_rootx()+(parent.winfo_width()-w.winfo_reqwidth())//2
            y=parent.winfo_rooty()+(parent.winfo_height()-w.winfo_reqheight())//2
            w.geometry(f'+{max(0,x)}+{max(0,y)}')
            prior=w.grab_current()
            w.grab_set()
            (yes if info or not danger else cancel).focus_set()
            parent.wait_window(w)
            if prior and prior.winfo_exists():prior.grab_set()
        finally:
            if self.window and self.window.winfo_exists():self.window.destroy()

class InfoDialog(ConfirmDialog):
    def __init__(self,ui,title,message):
        super().__init__(ui,title,message,'OK',False,True)

class ErrorDialog(ConfirmDialog):
    def __init__(self,ui,title,message):
        super().__init__(ui,title,message,'OK',False,True,True)

def notify(ui,kind,title,message,**kwargs):
    if (title=='Sobre o SK Rejoin' and kind=='showinfo') or (getattr(ui,'features',None) and ui.features.on('dialogs')):
        try:return {'askyesno':ConfirmDialog,'showinfo':InfoDialog,'showerror':ErrorDialog}[kind](ui,title,message).result
        except Exception:pass
    return getattr(messagebox,kind)(title,message,**kwargs)
