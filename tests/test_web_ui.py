import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ["LOCALAPPDATA"] = tempfile.mkdtemp()
import ui_preferences
import web_ui

assert ui_preferences.DEFAULTS["interface"] == "new"
assert web_ui.wanted({}) and web_ui.wanted({"interface": "new"}) and not web_ui.wanted({"interface": "classic"})
assert web_ui.token_ok(web_ui.TOKEN) and not web_ui.token_ok("") and not web_ui.token_ok(None)
html = web_ui.page(ROOT, 49327, "chave-de-teste")
assert "chave-de-teste" in html and "__KEY__" not in html
for route in ("/state", "/launch", "/reconnect", "/remove", "/profile", "/import", "/diagnostic", "/script", "/ui-mode", "/ui-action"):
    assert f'"{route}"' in html, route
with tempfile.TemporaryDirectory() as folder:
    exe = Path(folder) / "Microsoft" / "Edge" / "Application" / "msedge.exe"
    exe.parent.mkdir(parents=True)
    exe.write_text("")
    assert web_ui.find_browser({"PROGRAMFILES": folder}) == str(exe)
    assert web_ui.find_browser({"PROGRAMFILES": str(Path(folder) / "nada")}) is None
args = web_ui.command("edge.exe", 49327, "perfil")
assert args[1].startswith("--app=http://127.0.0.1:49327/ui?t=") and "--user-data-dir=perfil" in args
app_source = (ROOT / "app.py").read_text(encoding="utf-8")
for marker in ('"/ui-mode"', '"/ui-action"', "desktop.updates", "def do_GET", "web_ui.token_ok"):
    assert marker in app_source, marker
assert "--add-data \"web;web\"" in (ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
print("test_web_ui ok")
