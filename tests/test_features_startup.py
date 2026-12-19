"""Exercise the full desktop entry point with a temporary profile and no external services."""
import os, sys, tempfile, time
from pathlib import Path
from unittest.mock import patch
import tkinter as tk
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,{'LOCALAPPDATA':tmp}):
    import app,desktop,tray
    from features.storage import Store
    from features.privacy import create
    app.PORT=0
    assert Path(tmp) in app.accounts.ROOT.parents
    store=Store(app.accounts.ROOT)
    store.set('privacy',True)
    store.set('panel',True)
    store.data['pin']=create('4512')
    store.options['hidden']=True
    store.save()
    loop=tk.Tk.mainloop
    errors=[]
    def run(root):
        h=root.sk_hub
        assert h.engine.connection.path.parent==app.accounts.ROOT
        root.report_callback_exception=lambda *args:errors.append(str(args[:2]))
        root.after(750,root.quit)
        loop(root)
        try:
            assert h.locked and not h.ui.workspace.winfo_ismapped()
            assert not root.cget('menu')
            assert h.ui.place.cget('show')
            assert not errors,errors
        finally:root.destroy()
    with patch('tkinter.messagebox.showerror',side_effect=AssertionError('Erro ao iniciar')),patch.object(app,'watch'),patch.object(app.accounts,'reserve_multi_instance',return_value=(None,False)),patch.object(app,'startup_sequence'),patch.object(app,'restore_profiles'),patch.object(app.discord_control,'DiscordController'),patch.object(desktop.Desktop,'check_startup_update'),patch.object(desktop.Desktop,'refresh'),patch.object(tray,'attach',side_effect=ImportError),patch.object(tk.Tk,'mainloop',run):
        app.main()
    print('PASS isolated startup with saved PIN and privacy')
