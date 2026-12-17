"""Regression checks for the native dialog animation. No account access."""
import sys
import time
import tkinter as tk
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ui_workspace import WorkspaceUI


def check():
    root = tk.Tk()
    errors = []
    root.report_callback_exception = lambda *exc: errors.append(exc)
    owner = SimpleNamespace(ui_prefs={})
    window = tk.Toplevel(root)
    window.withdraw()
    WorkspaceUI.bind_open_fade(owner, window)
    samples = []
    window.bind('<Map>', lambda e: samples.append(window.attributes('-alpha'))
                if e.widget is window else None, add='+')
    try:
        for enabled, mode, expected in [(True,'suave',.32), (True,'reduzida',.78),
                                        (False,'suave',1), (True,'suave',.32)]:
            owner.ui_prefs.update(effectsEnabled=enabled, animationIntensity=mode)
            window.deiconify()
            root.update()
            assert abs(samples[-1] - expected) < .05, samples
            if len(samples) == 1:
                window.withdraw()
                root.update()
                continue
            if len(samples) == 4:
                window.destroy()
            deadline = time.monotonic() + .24
            while time.monotonic() < deadline:
                root.update()
                time.sleep(.005)
            if window.winfo_exists():
                assert window.attributes('-alpha') == 1
                window.withdraw()
                root.update()
        assert not errors, errors
        print('PASS dialog fade, reopen, reduced, disabled, interrupted', samples)
    finally:
        root.destroy()


if __name__ == '__main__':
    check()
