"""Tk integration with a temporary user directory and no live backend."""
import os
from pathlib import Path
import tempfile
import tkinter as tk
from types import SimpleNamespace
from unittest.mock import patch,Mock
import sys
import time


def run(tmp):
    from test_deck import Desktop,dispatch,ROOT
    from test_extras_window import spin
    from features.engine import Engine
    from features.hub import Hub
    from features import media
    from ui_nova import Dashboard
    import app,ui_preferences
    assert Path(tmp) in app.accounts.ROOT.parents
    ui_preferences.save(dict(theme='pink',customAccent='#854589',favoritesV1=['10004'],viewV1='Grade',onboarded=True))
    root=tk.Tk()
    errors=[]
    root.report_callback_exception=lambda *e:errors.append(e)
    engine=Engine(app.accounts.ROOT,app)
    engine.note=Mock()
    try:
        rows=[dict(userId=i,username=f'Player{i}',status='Online',connection='Conectado',age=2,connected=8040,
                   attempts=0,maxAttempts=3,rejoin=False,jobId='',profile={'place':123456}) for i in range(10001,10111)]
        rows[1].update(status='Abrindo',connection='Carregando',age=None,connected=None)
        rows[2].update(status='Erro',connection='Erro',errorCode=277,connected=None)
        rows[3].update(status='Desconectada',connection='Sem sessão',age=None,connected=None)
        state=dict(accounts=rows,version='0.15.8',waiting=0,busy=False,multi='',rejoin=0,startupStatus='',repo='')
        with patch.object(Desktop,'refresh'),patch.object(Desktop,'dispatch',dispatch),patch.object(Desktop,'check_startup_update'),patch.object(media.avatars,'batch',return_value={}):
            ui=Desktop(root,49327,'fixture',ROOT,{'place':123456})
            ui.features=h=Hub(ui,engine)
            ui.dashboard=d=Dashboard(ui)
            def wait(t=.08):
                spin(root,t)
                if errors:raise errors[0][1]
            def click(key):
                a,b,r,t,_=d.boxes[key]
                x,y=round((a+r)*d.s/2),round((b+t)*d.s/2)
                event=SimpleNamespace(x=x,y=y,x_root=x,y_root=y,state=0)
                assert d.hit(event)==key,(key,d.hit(event))
                d.click(event)
                d.drop(event)
                wait()
            def shot(name):
                if len(sys.argv)<2:return
                from PIL import ImageGrab
                c=d.c
                import ctypes
                hwnd=ctypes.windll.user32.GetParent(root.winfo_id())
                ImageGrab.grab(window=hwnd).save(Path(sys.argv[1])/('nova-'+name+'.png'))
            wait(.45)
            ui.refresh_done(state,None)
            wait(.35)
            assert d.active and len(d.keys)==110 and 'emptyDetails' not in d.boxes
            # Simulate a clock and changing connection counts for the chart only.
            now=int(time.time())
            d.history.clear()
            d.history.extend((now-60*(7-i),v) for i,v in enumerate([68,79,93,86,97,102,106,107]))
            d.signals['10001'].extend((now-59+i,n) for i,n in enumerate([3,4,3,2,4,4,3,4,3,3]*6))
            d.schedule()
            wait()
            shot('vazia')
            click('row:10001')
            assert ui.ids()==[10001]
            shot('clara')
            with patch('ui_nova.simpledialog.askstring',return_value='654321'):
                click('destination')
                assert ui.place.get()=='654321'
            click('star:10001')
            assert '10001' in ui.ui_prefs['favoritesV1']
            click('check:10002')
            assert len(ui.ids())==2
            click('select')
            assert len(ui.ids())==110
            click('select')
            assert not ui.ids()
            click('Conectadas')
            assert len(d.keys)==107,len(d.keys)
            click('Aguardando')
            assert d.keys==['10002'],d.keys
            click('Com erro')
            assert d.keys==['10003'],d.keys
            click('Desconectadas')
            assert d.keys==['10004'],d.keys
            click('Todas')
            click('Favoritas')
            assert set(d.keys)=={'10001','10004'}
            click('Todas')
            click('search')
            d.entry.insert(0,'Player10002')
            wait()
            assert d.keys==['10002']
            click('clear')
            click('row:10001')
            click('graph')
            assert ui.ui_prefs['novaCollapsed']
            def synchronized():
                for dashboard,role in [('bg','bg'),('surface','surface'),('ink','text'),
                                       ('line','border'),('soft','selection'),('control','button'),
                                       ('muted','muted'),('accent','primary')]:
                    assert d.p[dashboard]==ui.palette[role],(dashboard,d.p,ui.palette)
                assert d.c['bg']==ui.palette['bg']
                assert ui.preferences_view.t.surface==d.p['surface']
            backgrounds=set()
            for name in ('white','violet','blue','pink'):
                tile=ui.theme_cards[name]
                tile.command(tile.name)
                wait()
                synchronized()
                assert d.dark==(name!='white')
                backgrounds.add((d.p['bg'],d.p['surface'],d.p['sidebar']))
            assert len(backgrounds)==4
            dark=d.p.copy()
            original=ui.ui_prefs['theme'],ui.ui_prefs['customAccent']
            ui.custom_accent.delete(0,'end')
            ui.custom_accent.insert(0,'ffaa33')
            ui.apply_hex_button.invoke()
            wait()
            synchronized()
            assert d.p['accent']=='#FFAA33' and d.dark
            click('theme')
            assert not d.dark and d.p['accent']=='#FFAA33'
            click('theme')
            ui.ui_prefs['customAccent']=original[1]
            ui.choose_theme(original[0])
            wait()
            assert d.p==dark
            for mode in ('Compacto','Grade','Lista'):
                click(mode)
                assert d.mode==mode
                d.scroll(SimpleNamespace(delta=-120))
                wait()
                assert d.offset>0
                d.offset=0
            d.schedule()
            wait()
            shot('escura')
            for key,method in [('details','connection_details'),('delete','remove'),('profile','toggle_controls'),('launch','launch'),('reconnect','action'),('hb','heartbeat'),('add','manual_dialog')]:
                with patch.object(ui,method) as fn:
                    click(key)
                    fn.assert_called_once()
            for i in range(1,6):
                with patch.object(ui,'navigate_action') as nav:
                    click('nav'+str(i))
                    nav.assert_called_once()
            click('classic')
            wait(.35)
            assert ui.app_shell.winfo_ismapped() and ui.ids()==[10001]
            assert ui_preferences.load()['dashboardV2']=='classic'
            d.return_button.invoke()
            wait(.35)
            prefs=ui_preferences.load()
            assert prefs['dashboardV2']=='nova' and prefs['novaCollapsed'] and prefs['novaDark']
            assert prefs['viewV1']=='Grade' and prefs['theme']=='pink' and prefs['customAccent']=='#854589'
            assert set(prefs['favoritesV1'])=={'10004','10001'}
            assert ui.ids()==[10001] and len(ui.rows)==110
            ui.preferences_loaded((prefs,'dark'),None)
            wait()
            assert d.active and d.dark and d.mode=='Lista'
            h.store.set('privacy',True)
            d.schedule()
            wait()
            click('privacy')
            wait()
            assert d.private and not any('Player10001' in d.c.itemcget(i,'text') for i in d.c.find_all() if d.c.type(i)=='text')
            click('privacy')
            click('graph')
            root.geometry('960x600')
            wait(.3)
            shot('pequena')
            for mode in ('Grade','Compacto','Lista'):
                click(mode)
                assert d.visible
                d.offset=d.maximum
                d.schedule()
                wait()
                assert d.keys[-1] in d.visible
            for theme in ('violet','blue','mint','pink','red','orange','black','white'):
                ui.choose_theme(theme)
                wait()
                synchronized()
                if theme in ('black','white'):
                    assert d.dark==(theme=='black')
                for effects in (True,False):
                    ui.ui_prefs['effectsEnabled']=effects
                    for mode in ('Grade','Compacto','Lista'):
                        d.change_view(mode)
                        wait(.02)
                        assert d.visible and len(d.keys)==110
            assert ui.rows['10001']['profile']=={'place':123456}
            assert rows[0]['username']=='Player10001'
            ui.refresh_done(None,'Simulação')
            wait()
            assert d.failure
            ui.refresh_done(dict(state,accounts=[]),None)
            wait()
            assert not d.keys and not d.failure
            print('PASS 110 accounts, two layouts, selection, filters, favorites, actions, chart, modes, privacy, preferences and errors')
    finally:
        engine.close()
        root.destroy()


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp,patch.dict(os.environ,{'LOCALAPPDATA':tmp,'APPDATA':tmp}):run(tmp)
