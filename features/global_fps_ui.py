"""Tk controls for the one player-wide FPS preference."""
import tkinter as tk
from tkinter import ttk
from types import SimpleNamespace
from .dialogs import ConfirmDialog
from .global_fps import number
import windows
import theme


class Section:
    def __init__(self, ui, limiter):
        self.ui=ui
        self.limiter=limiter
        self.busy=False
        self.active=limiter.data['enabled']
        self.enabled=tk.BooleanVar(ui.root,self.active)
        self.text=tk.StringVar(ui.root,str(limiter.data.get('value') or ''))
        box=ui.fps_host
        self.box=box
        if getattr(ui, 'preferences_view', None):
            card = box.master.master
            card.pack(fill='x', padx=ui.preferences_view.m.p(4), pady=ui.preferences_view.m.p(6),
                      before=card.master.pack_slaves()[0])
            box.pack(fill='x')
        else:
            ui.label(box,'Limite de FPS global',size=15,bold=True).pack(anchor='w')
        from sk_settings.window import switch
        self.switch=switch(ui,box,classic=ttk.Checkbutton,text='Ativar limite de FPS',variable=self.enabled,command=self.toggle)
        self.switch.pack(fill='x',anchor='w',pady=(8,6))
        row=tk.Frame(box,bg=ui.palette['surface'])
        row.pack(fill='x')
        self.entry=ui.entry(row)
        self.entry.config(width=9,textvariable=self.text,validate='key',
            validatecommand=(box.register(self.valid),'%P'))
        self.entry.pack(side='left',ipady=5)
        self.entry.bind('<Return>',lambda _:self.apply())
        ui.label(row,'FPS   ·   Ex.: 60').pack(side='left',padx=8)
        self.apply_button=ui.settings_button(row,'Aplicar',self.apply,primary=True)
        self.apply_button.pack(side='left',padx=4)
        self.restore_button=ui.settings_button(row,'Restaurar valor original',self.restore)
        self.restore_button.pack(side='left',padx=4)
        self.info=ui.label(box,'',bold=True)
        self.info.pack(anchor='w',pady=(10,3))
        self.feedback=ui.label(box,'',wrap=520)
        help_text=('O valor é um teto. Seu PC pode render menos. O limite fica no Roblox mesmo após fechar '
                   'o SK Rejoin e também vale para aberturas externas. Reinicie as instâncias abertas para aplicar. '
                   'Um perfil ou ajuste de Otimizar pode limitar mais.')
        self.help=ui.label(box,help_text,wrap=520)
        self.help.pack(anchor='w')
        box.bind('<Configure>',self.resize,add='+')
        box.bind('<Map>',lambda _:self.run('read'),add='+')
        theme.apply(box,ui.palette,ui.ui_scale,ui.ui_prefs.get('effectsEnabled',True),
                    ui.ui_prefs.get('animationIntensity','suave'))

        if getattr(ui, 'preferences_view', None):
            box.configure(bg=ui.palette['surface'])

    def resize(self,event):
        for label in (self.feedback,self.help,self.info):
            label.configure(wraplength=max(180,event.width-48))

    @staticmethod
    def valid(value):
        return value=='' or (value.isascii() and value.isdigit())

    def open(self):
        self.ui.show_config()
        self.ui.select_config_section(1)
        self.entry.focus_set()

    def notify(self,message,error=False):
        if not self.feedback.winfo_manager():
            self.feedback.pack(anchor='w',pady=4,before=self.help)
        self.feedback.configure(text=message,fg=self.ui.palette['error' if error else 'success'])
        self.ui.notice.configure(text=message)

    def toggle(self):
        if self.enabled.get():self.apply()
        else:self.restore()

    def apply(self):
        if self.busy:return
        try:value=number(self.text.get())
        except ValueError as exc:
            self.enabled.set(self.active)
            self.notify(str(exc),True)
            return
        if value<10:
            dialog_ui=SimpleNamespace(root=self.ui.settings_window,palette=self.ui.palette,
                                      ui_scale=self.ui.ui_scale,bind_open_fade=self.ui.bind_open_fade)
            if not ConfirmDialog(dialog_ui,'Limite de FPS global','O jogo ficará muito lento. Continuar?',
                                 button='Aplicar').result:
                self.enabled.set(self.active)
                return
        self.run('apply',value)

    def restore(self):
        self.run('restore')

    def run(self,action,value=None):
        if self.busy:return
        modes=getattr(self.ui.features,'modes',None)
        if modes and modes.busy:
            self.enabled.set(self.active)
            return
        self.busy=True
        for w in (self.switch,self.entry,self.apply_button,self.restore_button):w.configure(state='disabled')
        limit=self.limiter
        def work():
            message=''
            failed=False
            try:
                if action=='apply':
                    limit.apply(value)
                    message=f'Limite global aplicado · {value} FPS.'
                elif action=='restore':
                    limit.restore()
                    message='Valor original restaurado. Limite global desativado.'
                if action!='read':
                    try:running=bool(windows.running())
                    except (OSError,ValueError):running=True
                    if running:message+=' As instâncias já abertas só passam a usar o novo limite quando forem reiniciadas.'
            except (ValueError,OSError) as exc:
                failed=True
                message=str(exc) if type(exc) is ValueError else 'Não foi possível gravar. Verifique as permissões.'
                limit.report('Erro de gravação do limite global · '+message)
            return limit.status(),message,failed

        def done(result):
            self.busy=False
            for w in (self.switch,self.entry,self.apply_button,self.restore_button):w.configure(state='normal')
            state,message,failed=result
            self.active=state['enabled']
            self.enabled.set(self.active)
            if not failed and action=='apply':self.text.set(str(state['value']))
            name='Ativo' if self.active else 'Desativado'
            current=state['current'] if state['current'] is not None else '—'
            original=state['original'] if state['original'] is not None else '—'
            self.info.config(text=f'{name}    ·    Atual no arquivo: {current}    ·    Original: {original}')
            if state.get('error'):self.notify(state['error'],True)
            elif message:self.notify(message,failed)
            else:self.feedback.pack_forget()

        def failed(_):
            done((dict(enabled=limit.data['enabled'],path='',current=None,original=None),
                  'Não foi possível acessar as configurações de FPS.',True))
        self.ui.features.work(work,done,failed=failed)
