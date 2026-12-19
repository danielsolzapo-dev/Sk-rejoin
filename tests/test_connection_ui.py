"""Run real Tk controls using only a disposable profile."""
import os,tempfile,tkinter as tk
from pathlib import Path
from unittest.mock import patch,Mock


def check(tmp):
    from test_deck import Desktop,ROOT,dispatch
    from test_extras_window import spin
    from features.engine import Engine
    from features.hub import Hub
    from features.connection import Connection
    from ui_nova import Dashboard
    import app
    assert Path(tmp) in app.accounts.ROOT.parents
    root=tk.Tk()
    errors=[]
    root.report_callback_exception=lambda *args:errors.append(args)
    engine=Engine(app.accounts.ROOT,app)
    engine.note=Mock()
    def widgets(node):
        for w in node.winfo_children():
            yield w
            yield from widgets(w)
    def press(node,label):
        next(w for w in widgets(node) if isinstance(w,tk.Button) and w['text'].startswith(label)).invoke()
        spin(root,.35)
        assert not errors,errors
    def top():
        return [w for w in root.winfo_children() if isinstance(w,tk.Toplevel)][-1]
    try:
        with patch.object(Desktop,'refresh'),patch.object(Desktop,'dispatch',dispatch),patch.object(Desktop,'check_startup_update'),patch('features.connection_ui.ram_suggestion',return_value=(8,3)):
            ui=Desktop(root,49327,'fixture',ROOT,{})
            ui.features=h=Hub(ui,engine)
            ui.dashboard=d=Dashboard(ui)
            ui.ids=lambda:[1,2]
            h.store.set('notifications',True)
            h.options['silent']=True
            for active in (True,False):
                d.switch(active)
                spin(root,.3)
                menu=h.menu if active else h.submenu
                menu.invoke('Conexão e fila')
                body=top()
                spin(root,.35)
                assert any('8 GB' in w['text'] for w in widgets(body) if isinstance(w,tk.Label))
                press(body,'Sugerir pela')
                assert engine.connection.data['slots']==1
                press(top(),'Salvar')
                assert Connection(engine).data['slots']==3
                press(body,'Mesmo servidor')
                next(w for w in widgets(top()) if isinstance(w,tk.Checkbutton)).invoke()
                press(top(),'Salvar')
                assert Connection(engine).data['servers']==({'1':2,'2':2} if active else {})
                press(body,'Adicionar horário')
                press(top(),'Salvar')
                assert len(Connection(engine).data['windows'])==1
                engine.connection.update({},1,'03:01')
                engine.connection.update({},2,'04:00')
                spin(root,.3)
                assert len(engine.notices)>=2
                press(body,'Remover ')
                assert not Connection(engine).data['windows']
                body.destroy()
                engine.connection.save(slots=1)
            assert not errors,errors
            print('PASS Nova + Clássica, RAM suggestion consent, selection, server toggle, maintenance, notifications and reload')
    finally:
        engine.close()
        root.destroy()


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp,patch.dict(os.environ,LOCALAPPDATA=tmp):check(tmp)
