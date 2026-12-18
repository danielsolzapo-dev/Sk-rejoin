"""Desktop regression tests using only fabricated state, with services mocked."""
import os
from pathlib import Path
import sys
import tempfile
import time
import tkinter as tk
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from desktop import Desktop


def dispatch(ui,path,data,callback):
    responses={
        '/history': {'entries':[]},
        '/diagnostic': {'checks':['Teste local']},
        '/script': {'script':'-- texto de teste'},
        '/check': {'available':'0.15.8','newer':False,'installable':False},
    }
    callback(responses.get(path,{'ok':True}),None)


def check():
    root=tk.Tk()
    errors=[]
    root.report_callback_exception=lambda *exc:errors.append(exc)
    try:
        with patch.object(Desktop,'refresh'), patch.object(Desktop,'dispatch',dispatch), patch.object(Desktop,'check_startup_update'):
            ui=Desktop(root,49327,'fixture',ROOT,{'place':123})
            rows=[dict(userId=i,username='Demo%02d'%i,status='Online',connection='Conectado',
                       age=1,connected=60,attempts=0,maxAttempts=3,rejoin=False,
                       jobId='',profile={'place':123}) for i in range(1,7)]
            ui.refresh_done(dict(accounts=rows,version='0.15.8',waiting=0,busy=False,multi='',rejoin=0,startupStatus='',repo=''),None)
            for _ in range(15):
                time.sleep(.02)
                root.update()
            deck=ui.deck
            mixed=[dict(rows[0],status='Desconectada',connection='Desconectada',age=None),
                   dict(rows[1],status='Abrindo',connection='Sem sessão',age=None),
                   dict(rows[2],status='Sem sinal',connection='Sem sinal',age=60),rows[3]]
            ui.refresh_done(dict(ui.state,accounts=mixed),None)
            pills={b.cget('text'):b for b in deck.pill_buttons}
            for title,uid in [('Desconectadas','1'),('Aguardando','2'),('Conectadas','4')]:
                pills[title].invoke()
                root.update()
                assert ui.table.get_children()==(uid,),title
            pills['Todas'].invoke()
            assert len(ui.table.get_children())==4
            for mode in ('Grade','Lista'):
                deck.switch(mode)
                for count in (0,1,100,1,0):
                    items=[dict(rows[0],userId=i+1,username='Demo%03d'%i) for i in range(count)]
                    ui.refresh_done(dict(ui.state,accounts=items),None)
                    root.update()
                    canvas=deck.cards
                    if count==100:
                        assert deck.scroll.winfo_ismapped()
                        canvas.event_generate('<MouseWheel>',delta=-120)
                        root.update()
                        assert canvas.canvasy(0)>0
                        ui.search.set('Demo043')
                        root.update()
                        assert len(deck.hit)==1
                    for delta in (120,-120,120,120):
                        canvas.event_generate('<MouseWheel>',delta=delta)
                        root.update()
                        assert canvas.canvasy(0)==0 and not deck.scroll.winfo_ismapped()
                    ui.search.set('')
                    root.update()
            ui.refresh_done(dict(ui.state,accounts=rows),None)
            deck.switch('Grade')
            root.update()
            assert len(deck.hit)==6
            def click(i,dx=90,state=0):
                x,y,end,_,_=deck.hit[i]
                deck.cards.event_generate('<Button-1>',x=int(end-dx),y=int(y+17),state=state)
                root.update()
            click(0)
            click(1,state=4)
            assert len(ui.ids())==2
            click(0,45)
            deck.only_favorites()
            root.update()
            assert len(ui.table.get_children())==len(ui.ids())==1
            deck.only_favorites()
            root.update()
            assert len(deck.hit)==6
            click(1)
            x,y,_,_,dest=deck.hit[2]
            deck.cards.event_generate('<ButtonRelease-1>',x=int(x+8),y=int(y+10))
            root.update()
            assert deck.hit[1][-1]==dest
            for mode in ('Lista','Compacto','Grade'):
                deck.switch(mode)
                root.update()
                assert deck.cards.winfo_ismapped()==(mode!='Compacto')
            for palette in ('white','black','pink','red','orange','mint','blue','violet'):
                ui.choose_theme(palette)
                root.update()
                assert ui.theme_choice.get()==palette
            ui.custom_accent.delete(0,'end')
            ui.custom_accent.insert(0,'#3bc')
            ui.apply_custom_accent()
            assert ui.palette['primary']=='#33BBCC'
            for name in ('diagnostic','history','heartbeat','updates','column_dialog','command_palette','first_run','connection_details','fps_dialog'):
                old=set(root.winfo_children())
                getattr(ui,name)()
                root.update()
                for widget in set(root.winfo_children())-old:
                    if isinstance(widget,tk.Toplevel):widget.destroy()
                ui.pending=False
            ui.show_optimization()
            root.update()
            assert ui.optimization_window.winfo_viewable()
            ui.optimization_window.withdraw()
            ui.show_config()
            assert [ui.config_sections.tab(tab,'text') for tab in ui.config_sections.tabs()] == ['Geral','Roblox','Aparência','Avançado']
            assert not hasattr(ui,'bootstrap_status')
            assert ui.config_multi.winfo_exists() and hasattr(ui,'block_acc')
            assert len(ui.config_nav_buttons)==len(ui.config_page_scroll)==4
            for i in range(len(ui.config_sections.tabs())):
                ui.select_config_section(i)
                root.update()
            ui.settings_window.withdraw()
            ui.toggle_controls()
            root.update()
            assert ui.profile_window.winfo_viewable()
            assert not errors,errors
            print('PASS grade, seleção, favoritos, arraste, modos, cores, janelas e configurações')
    finally:
        root.destroy()


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as temp, patch.dict(os.environ,{'LOCALAPPDATA':temp}):
        check()
