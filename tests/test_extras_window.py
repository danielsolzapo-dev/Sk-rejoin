"""Offline native UI matrix. All service and internet requests are fixtures."""
from pathlib import Path
import tempfile,sys,os,time,tkinter as tk
from unittest.mock import patch,Mock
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
            with patch('theme.work_area',return_value=(0,0,1920,1080)):
                ui=Desktop(root,49327,'fixture',ROOT,{'place':123456})
            # This matrix exercises the expanded panel (it auto-hides below 1000 px).
            root.maxsize(2600,1800)
            root.minsize(1280,760)
            root.geometry('1280x760+0+0')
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
            assert 0<len(h.media.faces)<110
            h.variables['avatars'].set(False)
            h.change('avatars')
            spin(root,.2)
            assert not ui.deck.cards.find_withtag('headshot')
            assert any(ui.deck.cards.itemcget(i,'text')=='DE' for i in ui.deck.cards.find_all() if ui.deck.cards.type(i)=='text')
            h.variables['avatars'].set(True)
            h.change('avatars')
            for k in NAMES:engine.store.set(k,True)
            h.options['silent']=True
            h.refresh_tools()
            ui.table.selection_set('10001')
            ui.refresh_done(state,None)
            h.hide()
            spin(root)
            assert 'DemoUser' not in ui.table.set('10001','account')
            h.hide()
            tools=h.account_tools
            ui.hb.invalid.add(10002)
            tools.render()
            assert '10002' in tools.issues and '(1)' in tools.tab.cget('text')
            tools.ignore('10002')
            assert not tools.issues
            ui.hb.invalid.clear()
            tools.view('DemoUser001 sem:apelido')
            assert len(ui.table.get_children())==0
            tools.view('DemoUser10001 sem:apelido')
            assert ui.table.get_children()==('10001',)
            with patch.object(h,'ask',return_value='Visão teste'):
                tools.save_view()
            assert 'Visão teste' in tools.cfg['views']
            ui.command_palette()
            spin(root,.1)
            for w in root.winfo_children():
                if isinstance(w,tk.Toplevel) and w.winfo_viewable():w.withdraw()
            tools.view('')
            ui.table.selection_set('10001')
            for fn in [tools.audit,tools.sheet_dialog,tools.settings,tools.open_issues]:
                windows=set(root.winfo_children())
                fn()
                spin(root,.05)
                for w in set(root.winfo_children())-windows:
                    if isinstance(w,tk.Toplevel):w.destroy()
            assert not errors,errors
            # The status bar and the new preset selector must fit every palette.
            h.modes.metrics.system=Mock(return_value=dict(cpu=22,ram=60,disk=31,battery=False))
            h.modes.save(monitor=True)
            spin(root,.35)
            h.modes.tick()
            spin(root,.3)
            assert '22%' in h.modes.footer.cget('text')
            timings=[]
            for mode in ('violet','blue','mint','pink','red','orange','black','white'):
                ui.choose_theme(mode)
                for effects in (True,False):
                    ui.ui_prefs['effectsEnabled']=effects
                    for view in ('Grade','Lista','Compacto'):
                        ui.deck.switch(view)
                        spin(root,.42)
                        deck=ui.deck
                        assert len(ui.table.get_children())==110
                        assert tools.views.winfo_viewable()
                        assert h.modes.footer.winfo_viewable() and h.modes.header.winfo_viewable()
                        assert h.modes.header.cget('bg')==ui.palette['button']
                        assert deck.panel.winfo_ismapped(),(root.geometry(),ui.compact_panel.master.winfo_width())
                        deadline=time.monotonic()+3
                        while not deck.panel.find_withtag('skin') and time.monotonic()<deadline:
                            spin(root,.03)
                        assert deck.panel.find_withtag('skin'),(mode,view,ui.table.selection(),h.media.targets,errors)
                        if view=='Compacto':
                            assert h.media.compact and all(h.media.face(k) for k in h.media.compact)
                            assert all(str(icon) in str(ui.table.item(k,'image')) for k,icon in h.media.compact.items())
                        else:
                            assert deck.cards.find_withtag('headshot'),(view,h.media.targets,errors)
                        widget=ui.table if view=='Compacto' else deck.cards
                        for pos in (.12,.35,.65,.92,0):
                            start=time.perf_counter()
                            widget.yview_moveto(pos)
                            root.update_idletasks()
                            timings.append(1000*(time.perf_counter()-start))
                            if pos==.65:assert widget.yview()[0]>.1
                        h.hide()
                        spin(root,.04)
                        assert not deck.panel.find_withtag('skin')
                        if view!='Compacto':assert not deck.cards.find_withtag('headshot')
                        assert not tools.views.winfo_viewable()
                        assert not h.media.face('10001')
                        assert any(deck.panel.itemcget(i,'text')=='DE' for i in deck.panel.find_all() if deck.panel.type(i)=='text')
                        h.hide()
                        spin(root,.04)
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
            print('Scroll ms n,median,p95,max',len(timings),*[round(sorted(timings)[i],2) for i in (len(timings)//2,int(len(timings)*.95),-1)])
            h.media.clear()
            assert not h.media.faces
            spin(root,.6)
            assert h.media.faces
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
