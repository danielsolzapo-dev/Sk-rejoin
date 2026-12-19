"""Native account controls with synthetic sessions, dialogs and a temporary CSV."""
import os
from pathlib import Path
import tempfile
import tkinter as tk
from types import SimpleNamespace
from unittest.mock import patch,Mock


def run(tmp):
    from test_deck import Desktop,dispatch,ROOT
    from test_extras_window import spin
    from features.engine import Engine
    from features.hub import Hub
    from features import accounts_ui
    import app
    assert Path(tmp) in app.accounts.ROOT.parents
    engine=Engine(app.accounts.ROOT,app)
    engine.store.set('avatars',False)
    engine.store.set('undo',True)
    engine.note=Mock()
    root=tk.Tk()
    errors=[]
    root.report_callback_exception=lambda *e:errors.append(e)
    try:
        with patch.object(Desktop,'refresh'),patch.object(Desktop,'dispatch',dispatch),patch.object(Desktop,'check_startup_update'),patch.object(app.accounts,'linked_status',return_value='invalid'):
            ui=Desktop(root,49327,'fixture',ROOT,{'place':42})
            ui.features=h=Hub(ui,engine)
            h.confirm=Mock(return_value=True)
            t=h.account_tools
            rows=[dict(userId=98765,username='DemoUser',status='Desconectada',connection='Sem sessão',
                       age=None,connected=None,attempts=0,maxAttempts=3,rejoin=False,saved=10,
                       jobId='',profile={'place':123456})]
            state=dict(accounts=rows,version='0.15.8',waiting=0,busy=False,multi='',rejoin=0,startupStatus='',repo='')
            ui.refresh_done(state,None)
            spin(root,.6)
            assert not t.issues
            t.check()
            spin(root,.5)
            assert t.issues['98765'][1]=='Reautenticar'
            rows[0]['saved']=11
            ui.refresh_done(state,None)
            spin(root,.1)
            assert not t.issues
            t.view('stat')
            t.suggest(SimpleNamespace(keysym='t'))
            spin(root,.05)
            assert t.hint.winfo_viewable()
            t.hint.winfo_children()[1].invoke()
            assert ui.search.get().startswith('status:')
            t.view('')
            csv=Path(tmp)/'lista.csv'
            with patch.object(accounts_ui.filedialog,'asksaveasfilename',return_value=str(csv)):
                t.export(True)
                spin(root,.6)
            assert 'DemoUser' not in csv.read_text(encoding='utf-8-sig')
            import csv as csvlib
            with csv.open(encoding='utf-8-sig',newline='') as f:entries=list(csvlib.reader(f,delimiter=';'))
            entries[1][2]='Teste'
            entries[1][3]='Farm'
            with csv.open('w',encoding='utf-8-sig',newline='') as f:csvlib.writer(f,delimiter=';').writerows(entries)
            with patch.object(accounts_ui.filedialog,'askopenfilename',return_value=str(csv)):
                t.import_file()
                spin(root,.5)
            assert not h.data['notes']
            def widgets(parent):
                for w in parent.winfo_children():
                    yield w
                    yield from widgets(w)
            next(w for w in widgets(root) if isinstance(w,tk.Button) and w.cget('text')=='Confirmar importação').invoke()
            assert h.data['notes']['98765']['alias']=='Teste'
            assert h.data['members']['98765'] in h.data['groups']
            t.undo()
            assert not h.data['notes'] and not h.data['members']
            t.audit()
            t.settings()
            spin(root,.2)
            assert not errors,errors
            print('PASS attention, recovery, suggestions, anonymous CSV preview, apply, undo, settings and audit')
    finally:
        engine.close()
        root.destroy()


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp,patch.dict(os.environ,{'LOCALAPPDATA':tmp}):run(tmp)
