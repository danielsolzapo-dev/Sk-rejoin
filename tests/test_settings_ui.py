"""Native preferences regression with disposable profiles and no live services."""
import os
import tempfile
import time
import tkinter as tk
from pathlib import Path
from unittest.mock import patch, Mock


def check(folder, scale, modern):
    from test_deck import Desktop, ROOT, dispatch
    from features.hub import Hub
    from features.engine import Engine
    from features.storage import load
    from features import NAMES
    from heartbeat.monitor import Monitor
    from sk_settings import window
    from sk_settings.window import Switch, descendants
    import app, ui_preferences
    assert Path(folder) in app.accounts.ROOT.parents
    engine = Engine(app.accounts.ROOT, app)
    engine.note = Mock()
    engine.configure = Mock()
    root = tk.Tk()
    errors = []
    root.report_callback_exception = lambda *exc: errors.append(exc)
    def settle(delay=.03):
        end = time.monotonic()+delay
        while time.monotonic()<end:
            root.update()
            if errors:
                raise errors[0][1]
            time.sleep(.004)
    try:
        with patch.object(Desktop,'refresh'), patch.object(Desktop,'dispatch',dispatch), \
             patch.object(Desktop,'check_startup_update'), patch.object(window,'ENABLED',modern), \
             patch('theme.scale_for',return_value=scale), patch('theme.work_area',return_value=(0,0,1920,1080)):
            ui = Desktop(root,49327,'fixture',ROOT,{})
            with patch.object(app.accounts,'accounts',return_value=[]):
                ui.hb = Monitor(app)
            ui.features = h = Hub(ui,engine)
            from features.global_fps_ui import Section
            assert Path(folder) in app.GLOBAL_FPS.folder.parents
            ui.global_fps = Section(ui, app.GLOBAL_FPS)
            ui.show_config()
            win = ui.settings_window
            win.geometry('%dx%d'%win.minsize() if modern else '900x640')
            settle(.2)
            assert len(ui.config_nav_buttons)==4
            for i in range(4):
                ui.select_config_section(i)
                settle()
                assert ui.config_sections.index('current')==i
                if modern and os.environ.get('SK_SETTINGS_SHOTS'):
                    import ctypes
                    from PIL import ImageGrab
                    win.lift()
                    settle(.3)
                    handle = ctypes.windll.user32.GetParent(win.winfo_id())
                    ImageGrab.grab(window=handle).save(Path(os.environ['SK_SETTINGS_SHOTS'])/f'settings-{i}.png')
                if modern:
                    assert ui.preferences_view.active == i
                    for w in descendants(ui.config_page_scroll[i][0]):
                        if isinstance(w, Switch) and w.winfo_manager():
                            assert w.toggle.winfo_ismapped(), w.title['text']
            if not modern:
                print('PASS original settings')
                return
            view = ui.preferences_view
            for term,index in [('notificacoes opcionais',0),('BLOCK ACC',1),
                               ('arredondamento',2),('Discord',3),('seguranca',0),('Avancado',3),('Geral',0)]:
                ui.find_setting(term)
                settle(.17)
                assert view.active==index,(term,view.active)
            view.query.set('')
            switches = {str(w.toggle.var):w for w in descendants(win) if isinstance(w,Switch)}
            def click(var):
                row = switches[str(var)]
                before = var.get()
                row.invoke()
                settle(.09)
                assert var.get()!=before,row.title['text']
            if scale==1:
                for key in list(NAMES)+list(reversed(NAMES)):
                    if key=='resources' and not switches[str(h.variables[key])].winfo_manager():
                        continue
                    var = h.variables[key]
                    with patch.object(h,'confirm',return_value=True):
                        click(var)
                    if key=='privacy' and var.get():
                        h.hide()
                        assert all(entry.cget('show')=='•' for entry in ui.discord_fields.values())
                        h.hide()
                        assert not ui.discord_fields['user_id'].cget('show')
                        assert ui.discord_fields['token'].cget('show')=='•'
                    until = time.monotonic()+3
                    while load(h.store.path).get('features',{}).get(key,{}).get('enabled')!=var.get():
                        assert time.monotonic()<until, key
                        settle()
                for key, var in [('minimizeToTray',ui.minimize_option),('notifications',ui.notify_option),
                                 ('effectsEnabled',ui.effects_option)]:
                    for _ in range(2):
                        click(var)
                        assert ui_preferences.load()[key]==var.get(),key
                for _ in range(2):
                    click(ui.hb_new)
                    assert load(ui.hb.path)['new']==ui.hb_new.get()
                def block(path,data,done):
                    assert path=='/block-acc' and data=={'enabled':ui.block_acc.get()}
                    done(data,None)
                with patch.object(ui,'dispatch',block):
                    click(ui.block_acc)
                    click(ui.block_acc)
                with patch.object(ui,'run') as submit:
                    ui.save_discord_settings()
                    path,payload,_=submit.call_args.args
                    assert path=='/discord/config' and not payload['token'] and not payload['webhook_url']
                    assert set(payload)==set(ui.discord_fields)|{'enabled','clear_webhook'}
                for var in (ui.discord_enabled, ui.discord_clear_webhook):
                    click(var)
                    click(var)
                for key,(slider,_) in ui.visual_scales.items():
                    slider.set(int(slider['to']))
                ui.save_cards()
                settle(.15)
                assert ui_preferences.load()['cardsV1']=={k:w.get() for k,(w,_) in ui.visual_scales.items()}
                ui.custom_accent.delete(0,'end')
                ui.custom_accent.insert(0,'#abc')
                ui.apply_custom_accent()
                settle(.15)
                assert ui_preferences.load()['customAccent']=='#AABBCC'
            ui.select_config_section(2)
            for key,tile in ui.theme_cards.items():
                tile.command(tile.name)
                settle(.09)
                assert tile.selected and ui_preferences.load()['theme']==key
            assert len(ui.theme_cards)==8
            print('PASS preferences',scale,flush=True)
    finally:
        engine.close()
        root.destroy()


if __name__=='__main__':
    import subprocess, sys
    if len(sys.argv)==1:
        for arg in ('old','1','1.25','1.5'):
            subprocess.run([sys.executable,__file__,arg],check=True)
    else:
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, LOCALAPPDATA=folder, APPDATA=folder):
            arg=sys.argv[1]
            check(folder,1 if arg=='old' else float(arg),arg!='old')
