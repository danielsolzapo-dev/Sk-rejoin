"""Real Tk widgets, isolated preferences, mocked services and no game processes."""
import os
import tempfile
import time
import tkinter as tk
from pathlib import Path
from unittest.mock import patch
def run():
    from test_deck import Desktop,ROOT,dispatch
    from features.global_fps_ui import Section
    from features.hub import Hub
    from features.engine import Engine
    import app
    limit=app.GLOBAL_FPS
    folder=Path(os.environ['LOCALAPPDATA'])/'Roblox'
    assert limit.folder==folder
    folder.mkdir()
    path=folder/'GlobalBasicSettings_13.xml'
    raw=b'<Properties><int name="FramerateCap">999</int></Properties>'
    path.write_bytes(raw)
    root=tk.Tk()
    errors=[]
    root.report_callback_exception=lambda *args:errors.append(str(args[:2]))
    engine=Engine(app.accounts.ROOT,app)
    try:
        def spin(duration=.05):
            stop=time.monotonic()+duration
            while time.monotonic()<stop:
                root.update()
                time.sleep(.005)
            assert not errors,errors
        def wait():
            deadline=time.monotonic()+5
            spin()
            while section.busy and time.monotonic()<deadline:spin()
            assert not section.busy
        with patch.object(Desktop,'dispatch',dispatch),patch.object(Desktop,'refresh'),patch.object(Desktop,'check_startup_update'),patch.object(app.windows,'running',return_value={22}),patch.object(app.windows,'close_bound',side_effect=AssertionError()):
            ui=Desktop(root,49327,'fixture',ROOT,{})
            ui.features=Hub(ui,engine)
            section=ui.global_fps=Section(ui,limit)
            section.open()
            wait()
            assert not section.enabled.get() and not section.entry.get()
            assert not section.feedback.winfo_manager()
            assert all(path.name not in w.cget('text') for w in section.box.winfo_children() if isinstance(w,tk.Label))
            section.switch.invoke()
            assert 'Digite um valor' in section.feedback.cget('text') and not section.enabled.get()
            section.entry.insert(0,'abc23!')
            assert section.entry.get()==''
            section.entry.insert(0,'5')
            with patch('features.global_fps_ui.ConfirmDialog') as confirm:
                confirm.return_value.result=False
                section.apply()
                confirm.assert_called_once()
            assert path.read_bytes()==raw
            section.text.set('20')
            section.switch.invoke()
            wait()
            assert section.enabled.get() and '>20<' in path.read_text()
            assert 'reiniciadas' in section.feedback.cget('text')
            assert section.feedback.winfo_ismapped()
            assert '999' in section.info.cget('text')
            for name in ('violet','blue','mint','pink','red','orange','black','white'):
                for effects in (False,True):
                    ui.ui_prefs['effectsEnabled']=effects
                    ui.choose_theme(name)
                    spin()
                    assert section.entry.winfo_ismapped() and section.restore_button.winfo_ismapped()
                    assert section.restore_button.winfo_x()+section.restore_button.winfo_width()<=section.restore_button.master.winfo_width()+1,(name,section.restore_button.master.winfo_width())
            section.text.set('60')
            section.entry.focus_force()
            spin()
            section.entry.event_generate('<Return>')
            wait()
            assert '>60<' in path.read_text()
            section.switch.invoke()
            wait()
            assert not section.enabled.get() and path.read_bytes()==raw
            section.apply()
            wait()
            section.restore_button.invoke()
            wait()
            assert not section.enabled.get() and path.read_bytes()==raw
            ui.fps_dialog()
            spin()
            assert ui.profile_fps.get()=='10' and ui.opt_fps.get()=='10'
            report,_=app.discord_control.DiscordController._status_payload({'accounts':[{'age':1}]})
            assert '1 ativas' in report['embeds'][0]['fields'][0]['value']
            print('PASS global FPS controls, 8 themes x 2 effects, old FPS dialog, Discord status fixture')
    finally:
        engine.close()
        root.destroy()

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as temp,patch.dict(os.environ,{'LOCALAPPDATA':temp}):run()
