"""Exercise both Tk views with mock transport and a disposable English profile."""
import os,tempfile,tkinter as tk
from pathlib import Path
from unittest.mock import patch,Mock


def check(tmp):
    from test_deck import Desktop,ROOT,dispatch
    from test_extras_window import spin
    from features.engine import Engine
    from features.hub import Hub
    from features import personal,automatic
    from features.storage import load
    from ui_nova import Dashboard
    import app,ui_text,data_home
    assert Path(tmp) in app.accounts.ROOT.parents
    root=tk.Tk()
    errors=[]
    root.report_callback_exception=lambda *args:errors.append(args)
    engine=Engine(app.accounts.ROOT,app)
    engine.note=Mock()
    ui_text.configure('en')
    def settle():
        spin(root,.3)
        assert not errors,errors
    def descendants(w):
        for child in w.winfo_children():
            yield child
            yield from descendants(child)
    try:
        with patch.object(Desktop,'refresh'),patch.object(Desktop,'dispatch',dispatch),patch.object(Desktop,'check_startup_update'):
            ui=Desktop(root,49327,'fixture',ROOT,{})
            ui.features=h=Hub(ui,engine)
            ui.dashboard=d=Dashboard(ui)
            p=h.personal
            settle()
            assert {k for w,k in p.scripts}==set(personal.LOCAL),set(personal.LOCAL)-{k for w,k in p.scripts}
            old=root.bind('<Control-f>')
            assert old
            p.bind(dict(personal.DEFAULT,find='Ctrl+G'))
            assert not root.bind('<Control-f>') and root.bind('<Control-g>')==old
            p.bind(personal.DEFAULT)
            assert root.bind('<Control-f>')==old
            p.action('hold',None,p.stop)
            assert engine.connection.suspended
            p.action('hold',None,p.stop)
            assert not engine.connection.suspended
            h.locked=True
            p.action('hold',None,p.stop)
            assert not engine.connection.suspended
            h.locked=False
            for active in (True,False):
                d.switch(active)
                settle()
                for fn in (p.shortcuts,p.auto.show,lambda:data_home.settings(h),lambda:ui_text.settings(h)):
                    body=fn()
                    settle()
                    body.winfo_toplevel().destroy()
                for color in automatic.COLORS:
                    ui.ui_prefs['effectsEnabled']=color!='white'
                    p.save(mode='Windows',day=color,night='black')
                    p.auto.apply('light')
                    settle()
                    assert ui.theme_choice.get()==color
                    if active:
                        assert d.dark==(color!='white')
                        assert any(d.c.itemcget(i,'text')=='Accounts' for i in d.c.find_all() if d.c.type(i)=='text')
                p.save(mode='Manual')
                p.auto.check()
                settle()
            body=ui_text.settings(h)
            next(w for w in descendants(body) if isinstance(w,tk.ttk.Combobox)).current(1)
            next(w for w in descendants(body) if isinstance(w,tk.Button) and w['text']=='Save').invoke()
            settle()
            assert load(p.path)['language']=='en'
            ui.updates()
            settle()
            assert any(isinstance(w,tk.Button) and w['text']=='GitHub release notes' for w in descendants(root))
            print('PASS local shortcut remap and restore, PIN guard, pause, preferences, 8 automatic themes x two dashboards, English controls, updates')
    finally:
        engine.close()
        root.destroy()


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp,patch.dict(os.environ,LOCALAPPDATA=tmp):check(tmp)
