"""Standalone smoke test with Pillow unavailable and a custom background saved."""
import os
import sys
import tempfile
import tkinter as tk
from pathlib import Path
from unittest.mock import patch

def check():
    from test_deck import Desktop, ROOT, dispatch
    import app
    from features.hub import Hub
    from features.engine import Engine
    root=tk.Tk()
    errors=[]
    root.report_callback_exception=lambda *args:errors.append(args)
    engine=Engine(Path(os.environ['LOCALAPPDATA']),app)
    try:
        with patch.object(Desktop,'refresh'),patch.object(Desktop,'dispatch',dispatch),patch.object(Desktop,'check_startup_update'):
            ui=Desktop(root,49327,'fixture',ROOT,{'place':123})
            ui.features=Hub(ui,engine)
            ui.ui_prefs['backgroundV1']=str(ROOT/'artwork'/'portrait.png')
            row=dict(userId=1,username='Demo',status='Online',connection='Conectado',age=1,connected=60,
                     attempts=0,maxAttempts=3,rejoin=False,jobId='',profile={'place':123})
            ui.refresh_done(dict(accounts=[row],version='0.15.8',waiting=0,busy=False,multi='',rejoin=0,startupStatus='',repo=''),None)
            ui.table.selection_set('1')
            for mode in ('Grade','Lista','Compacto'):
                ui.deck.switch(mode)
                root.update()
                assert not errors,errors
                if mode=='Compacto':
                    assert ui.table.item('1','text')=='DE'
                else:
                    canvas=ui.deck.cards
                    assert any(canvas.itemcget(i,'text')=='DE' for i in canvas.find_all() if canvas.type(i)=='text')
            print('PASS initials without Pillow in three views')
    finally:
        engine.close()
        root.destroy()

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp,patch.dict(os.environ,{'LOCALAPPDATA':tmp}),patch.dict(sys.modules,{'PIL':None}):
        check()
