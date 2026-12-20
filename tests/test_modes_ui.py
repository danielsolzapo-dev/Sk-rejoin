"""Exercise native controls against local fixtures only."""
import os
import tempfile
import tkinter as tk
from pathlib import Path
from unittest.mock import Mock,patch
from types import SimpleNamespace



def run(tmp):
    from test_deck import Desktop,ROOT,dispatch
    from test_extras_window import spin
    from test_modes import XML
    from features.engine import Engine
    from features.hub import Hub
    from features import window_layout,mini
    from features.global_fps_ui import Section
    import app
    root=tk.Tk()
    errors=[]
    root.report_callback_exception=lambda *args:errors.append(args)
    assert Path(tmp) in app.accounts.ROOT.parents
    app.GLOBAL_FPS.folder.mkdir()
    xml=app.GLOBAL_FPS.folder/'GlobalBasicSettings_13.xml'
    xml.write_bytes(XML)
    app.HB=SimpleNamespace(c={'new':True})
    app.HB.configure=app.HB.c.update
    engine=Engine(app.accounts.ROOT,app)
    screens={'A':((0,0,1920,1080),(0,0,1920,1040),96,True)}
    try:
        with patch.object(Desktop,'refresh'),patch.object(Desktop,'dispatch',dispatch),patch.object(Desktop,'check_startup_update'),patch.object(app,'record'),patch.object(window_layout,'monitors',return_value=screens):
            ui=Desktop(root,49327,'fixture',ROOT,{})
            ui.hb=app.HB
            ui.features=h=Hub(ui,engine)
            ui.global_fps=Section(ui,app.GLOBAL_FPS)
            h.confirm=Mock(return_value=True)
            h.store.set('undo',True)
            h.store.set('mini',True)
            h.refresh_tools()
            m=h.modes
            spin(root,.7)
            def settle():
                import time
                spin(root,.5)
                deadline=time.monotonic()+6
                while (m.busy or m.configuring or m.sampling) and not errors and time.monotonic()<deadline:
                    spin(root,.05)
                assert not errors,errors
                assert not m.busy and not m.configuring and not m.sampling
            m.preview('Equilibrado')
            settle()
            assert b'>60<' in xml.read_bytes() and not ui.hb_new.get()
            h.move(False)
            settle()
            assert xml.read_bytes()==XML and ui.hb_new.get()
            h.move(True)
            settle()
            assert b'>60<' in xml.read_bytes()
            m.previous()
            settle()
            assert xml.read_bytes()==XML
            m.save(monitor=True)
            settle()
            m.metrics.system=Mock(return_value=dict(cpu=12,ram=40,disk=30,battery=True))
            m.metrics.instances=Mock(return_value={1:(140,None)})
            m.panel()
            spin(root,.3)
            m.tick()
            settle()
            assert '12%' in m.footer.cget('text')
            assert '140 MB' in m.instances.cget('text'),(m.instances.cget('text'),m.instances.winfo_viewable(),m.metrics.instances.call_count,errors)
            m.instances.winfo_toplevel().destroy()
            m.save(rules=dict(m.model.data['rules'],battery=True))
            settle()
            m.tick()
            settle()
            assert b'>15<' in xml.read_bytes() and app.HB.c['new']
            m.metrics.system.return_value['battery']=False
            m.tick()
            settle()
            assert xml.read_bytes()==XML and len(engine.notices)>=2
            for fn in [m.organizer,m.editor,lambda:m.edit('Economia'),m.automation,lambda:mini.show(h)]:
                before=set(root.winfo_children())
                fn()
                spin(root,.35)
                created=[w for w in set(root.winfo_children())-before if isinstance(w,tk.Toplevel)]
                assert created,(fn,errors)
                for w in created:w.destroy()
            assert not errors,errors
            print('PASS preset, undo, redo, return, footer, auto enter/exit, alerts, window controls, mini')
    finally:
        engine.close()
        root.destroy()

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp,patch.dict(os.environ,{'LOCALAPPDATA':tmp}):run(tmp)
