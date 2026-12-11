"""Nova interface do SK Rejoin, servida pela API local e aberta em janela própria do Edge/Chrome.

A interface clássica (Tk) continua no app; este módulo só serve a página e abre a janela.
"""
import os
import secrets
import subprocess
import base64
from pathlib import Path

import ui_preferences

TOKEN = secrets.token_urlsafe(24)
PROCESS = None
BROWSERS = (("Microsoft", "Edge", "Application", "msedge.exe"), ("Google", "Chrome", "Application", "chrome.exe"))
CSP = "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; connect-src 'self'; base-uri 'none'; form-action 'none'"


def wanted(prefs=None):
    return (prefs if prefs is not None else ui_preferences.load()).get("interface", "new") != "classic"


def token_ok(value):
    return isinstance(value, str) and secrets.compare_digest(value, TOKEN)


def page(assets, port, key):
    root = Path(assets)
    html = (root / "web" / "index.html").read_text(encoding="utf-8")
    icon_path = root / 'artwork' / 'portrait.png'
    icon = base64.b64encode(icon_path.read_bytes()).decode('ascii') if icon_path.is_file() else ''
    return html.replace("__PORT__", str(int(port))).replace("__KEY__", key).replace('__ICON__', icon)


def find_browser(environ=None):
    environ = os.environ if environ is None else environ
    for base in (environ.get(name) for name in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA")):
        for relative in BROWSERS:
            if base and Path(base, *relative).is_file():
                return str(Path(base, *relative))
    return None


def command(exe, port, profile):
    return [exe, f"--app=http://127.0.0.1:{int(port)}/ui?t={TOKEN}", f"--user-data-dir={profile}",
            "--window-size=784,420", "--no-first-run", "--no-default-browser-check"]


def window_open():
    return PROCESS is not None and PROCESS.poll() is None


def open_window(port):
    global PROCESS
    if window_open():
        return True
    exe = find_browser()
    if not exe:
        return False
    profile = ui_preferences.location().parent / "web-profile"
    try:
        PROCESS = subprocess.Popen(command(exe, port, profile))
    except OSError:
        return False
    return True


def close_window():
    if window_open():
        PROCESS.terminate()
