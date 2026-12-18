"""Offline native UI matrix. All service and internet requests are fixtures."""
from pathlib import Path
import tempfile,sys,os,time,tkinter as tk
from unittest.mock import patch
from types import SimpleNamespace
from test_deck import Desktop,dispatch,ROOT
from features import NAMES,media,mini,dialogs,panel,privacy
from features.hub import Hub
from features.engine import Engine
from PIL import Image

def spin(root,duration=.03):
    end=time.monotonic()+duration
    while time.monotonic()<end:root.update();time.sleep(.005)

def test():
    import app
    errors=[]
    root=tk.Tk()
    root.report_callback_exception=lambda *args:errors.append(str(args[:2]))
    engine=Engine(Path(os.environ['LOCALAPPDATA']),app)
    try:
        rows=[dict(userId=i,username='DemoUser%03d'%i,status='Online',connection='Conectado',
                   age=1,connected=60,attempts=0,maxAttempts=3,rejoin=True,place=123456,
                   jobId='example',profile={'place':123456}) for i in range(10001,10111)]
        with patch.object(Desktop,'refresh'),patch.object(Desktop,'check_startup_update'),patch.object(Desktop,'dispatch',dispatch),patch.object(media.avatars,'batch',lambda _,ids,body,cancelled:{i:(Image.new('RGBA',(96,96),'cyan'),86400) for i in ids}),patch.object(media.games,'names',lambda _,ids:{i:'Demo' for i in ids}),patch.object(media.games,'game',lambda *_:('Game',None)),patch.object(engine,'note'):
            ui=Desktop(root,49327,'fixture',ROOT,{'place':123456})
            from heartbeat.monitor import Monitor
            with patch.object(app.accounts,'accounts',return_value=rows):
                ui.hb=Monitor(app)
            ui.hb.configure({'new':True})
            for row in rows:
                row['heartbeat']=ui.hb.signals[row['userId']].summary(time.monotonic())
            ui.features=h=Hub(ui,engine)
            state=dict(accounts=rows,version='0.15.8',waiting=0,busy=False,multi='',rejoin=0,startupStatus='',repo='')
            ui.refresh_done(state,None)
            spin(root,.5)
            assert [k for k in NAMES if h.on(k)]==['avatars']
            for k in NAMES:engine.store.set(k,True)
            h.options['silent']=True
            h.refresh_tools()
            ui.table.selection_set('10001')
            ui.refresh_done(state,None)
            h.hide()
            spin(root)
            assert 'DemoUser' not in ui.table.set('10001','account')
            h.hide()
            for mode in ('violet','blue','mint','pink','red','orange','black','white'):
                ui.choose_theme(mode)
                for effects in (True,False):
                    ui.ui_prefs['effectsEnabled']=effects
                    for view in ('Grade','Lista','Compacto'):
                        ui.deck.switch(view)
                        spin(root,.012)
                        assert len(ui.table.get_children())==110
                    ui.show_config()
                    for i in range(4):ui.select_config_section(i);root.update_idletasks()
                    ui.settings_window.withdraw()
                    if errors:raise AssertionError(errors[:3])
                ui.heartbeat()
                spin(root,.35)
                assert ui.hb_window.winfo_exists()
                assert ui.hb_new.get()
                def widgets(parent):
                    for w in parent.winfo_children():
                        yield w
                        yield from widgets(w)
                tables=[w for w in widgets(ui.hb_window) if w.winfo_class()=='Treeview']
                assert len(tables)==1,errors
                # Wait for the asynchronously populated table, not a fixed rendering duration.
                deadline=time.monotonic()+4
                while len(tables[0].get_children())!=110 and time.monotonic()<deadline and not errors:
                    spin(root,.05)
                assert len(tables[0].get_children())==110,errors
                assert not errors,errors
                ui.hb_window.destroy()
                print(mode,'OK',flush=True)
            for fn in (h.groups,h.library,h.add_place,h.notes,h.scheduler,h.statistics,h.performance,h.inbox,h.daily_options,h.discord_options,h.quiet_form,h.options_form,h.export_backup,lambda:mini.show(h)):
                before=set(root.winfo_children())
                fn()
                spin(root,.08)
                for w in set(root.winfo_children())-before:
                    if isinstance(w,tk.Toplevel):w.destroy()
            h.data['pin']=privacy.create('3456')
            h.lock()
            spin(root)
            assert not ui.workspace.winfo_ismapped()
            assert not errors,errors[:5]
            print('PASS UI 110 profiles, 8 themes, effects on/off, optional windows, masking and lock')
    finally:
        if 'ui' in locals() and hasattr(ui,'hb'):ui.hb.close()
        engine.close()
        root.destroy()

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as temp,patch.dict(os.environ,{'LOCALAPPDATA':temp}):test()
