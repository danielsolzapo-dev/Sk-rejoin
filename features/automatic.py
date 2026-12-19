"""Automatic palette selection. Manual preferences remain intact."""
import time
import theme
from .connection import window,inside

COLORS=dict(violet='Violeta',blue='Azul',mint='Menta',pink='Rosa',red='Vermelho',
            orange='Laranja',black='Preto',white='Branco')
MODES=['Manual','Windows','Horário']


def target(cfg,clock,windows):
    mode=cfg.get('mode')
    if mode not in MODES[1:]:return None
    try:
        light=windows=='light' if mode=='Windows' else inside(window('',cfg['start'],cfg['end']),clock)
        color=cfg['day' if light else 'night']
        return color if color in COLORS else None
    except (KeyError,TypeError,ValueError):return None


class Automatic:
    def __init__(self,p):
        self.owner=p
        self.h=p.h
        self.ui=p.h.ui
        self.active=None
        self.h.button(self.ui.appearance_page,'Tema automático',self.show).pack(anchor='w',padx=16,pady=4)
        self.h.root.after(350,self.poll)

    def show(self):
        cfg=self.owner.data
        def options(first,values):return sorted(values,key=lambda v:v!=first)
        def save(d):
            window('',d['start'],d['end'])
            for key in ('day','night'):d[key]=next(k for k,v in COLORS.items() if v==d[key])
            self.owner.save(**d)
            self.check()
        return self.h.form('Tema automático',[
            ('mode','Modo',options(cfg.get('mode','Manual'),MODES)),
            ('day','Claro ou dia',options(COLORS.get(cfg.get('day'),'Branco'),COLORS.values())),
            ('night','Escuro ou noite',options(COLORS.get(cfg.get('night'),'Violeta'),COLORS.values())),
            ('start','Início do dia (HH:MM)',cfg.get('start','07:00')),
            ('end','Início da noite (HH:MM)',cfg.get('end','19:00'))],save)

    def poll(self):
        self.check()
        self.h.root.after(15000,self.poll)

    def check(self):
        if self.owner.data.get('mode')=='Windows':self.h.work(theme.windows_theme,self.apply)
        else:self.apply(None)

    def apply(self,windows):
        choice=target(self.owner.data,time.strftime('%H:%M'),windows)
        if self.h.locked or (choice==self.active and (not choice or self.ui.theme_choice.get()==choice)):return
        ui=self.ui
        self.active=choice
        ui.apply_theme(choice or ui.ui_prefs.get('theme','violet'))
        if getattr(ui,'dashboard',None):ui.dashboard.schedule()
        if ui.ui_prefs.get('effectsEnabled',True) and ui.root.state() in ('normal','zoomed'):
            def fade(i):
                ui.root.attributes('-alpha',.90+.02*i)
                if i<5:ui.root.after(22,fade,i+1)
            fade(0)
