"""Opt-in local, read-only snapshot. No account credentials or signal payloads."""
import json
import os
from pathlib import Path
import secrets
import threading
import time
from heartbeat.health import idle, IDLE, WAIT, OK, LOST, PAUSE

ROUTE = '/bloxtracker/v1/accounts'
HINT = Path(os.environ.get('LOCALAPPDATA', Path.home())) / 'RejoinDesk' / 'snapshot-port.json'
lock = threading.Lock()
requests = []
hub = None
enabled = False


def attach(owner):
    global hub, enabled
    import tkinter as tk
    import accounts
    from sk_settings.window import section, switch
    ui = owner.ui
    path = accounts.ROOT / 'tracker-sharing.json'
    def save():
        global enabled
        desired = flag.get()
        enabled = False
        try:
            if desired:
                accounts.write(HINT, {'port':ui.port})
            accounts.write(path, {'enabled':desired})
            enabled = desired
        except OSError:
            flag.set(False)
            owner.notice('Não foi possível salvar o compartilhamento.')
    hub = owner
    try:
        saved = json.loads(path.read_text(encoding='utf8')).get('enabled') is True
    except (OSError, ValueError, AttributeError):
        saved = False
    flag = tk.BooleanVar(ui.root, saved)
    if saved:
        save()
    parent = getattr(ui, 'heartbeat_preferences', None)
    if parent is None:
        parent = section(ui, ui.advanced_page, 'Heartbeat', 'heartbeat')
    switch(ui, parent, 'Compartilhar com o BloxTracker', flag, save,
           'Somente leitura neste PC. A privacidade oculta os nomes.').pack(fill='x', pady=4)


    def copy_key():
        if not enabled or owner.locked or owner.hidden_data:
            owner.notice('Ative o compartilhamento e desative a privacidade para copiar.')
            return
        root = ui.root
        key = ui.hb.a.KEY
        def expire():
            try:
                if root.clipboard_get() == key:
                    root.clipboard_clear()
            except tk.TclError:
                pass
        try:
            root.clipboard_clear()
            root.clipboard_append(key)
            root.after(30000, expire)
            owner.notice('Cole a chave no BloxTracker em até 30 segundos.')
        except tk.TclError:
            owner.notice('Área de transferência indisponível.')
    from tkinter import ttk
    ttk.Button(parent, text='Copiar chave do Heartbeat', command=copy_key).pack(anchor='w')


def snapshot(app, private, now):
    rows = []
    with app.LOCK:
        for account in app.accounts.accounts():
            uid = account['userId']
            beat = app.LIVE.get(uid, {})
            signal = app.HB.signals.get(uid) if app.HB and app.HB.c['new'] else None
            stats = signal.summary(now) if signal else {}
            age = max(0, now-beat['received']) if beat else None
            state = stats.get('state') or (WAIT if age is None else OK if age<20 else LOST)
            if state != PAUSE and idle(uid, app):
                state = IDLE
            if state == WAIT:
                state = 'Aguardando'
            rows.append(dict(userId=uid, username='' if private else account.get('username',''),
                             state=state, age=stats.get('age',age), placeId=beat.get('place'),
                             jobId=beat.get('jobId',''), loss=stats.get('loss'), ping=None,
                             connected=round(max(0,now-beat['since'])) if beat and state not in
                             (IDLE, LOST, PAUSE, 'Aguardando') else None))
    return {'accounts':rows}


def serve(handler, app):
    if handler.path != ROUTE or not enabled or not hub:
        return handler.reply(404,{})
    if handler.client_address[0]!='127.0.0.1' or not handler.local() or handler.headers.get('Origin'):
        return handler.reply(403,{})
    now = time.monotonic()
    with lock:
        requests[:] = [t for t in requests if now-t < 60]
        limited = len(requests)>=30
        if not limited:
            requests.append(now)
    if limited:
        return handler.reply(429,{})
    if not secrets.compare_digest(handler.headers.get('X-Heartbeat-Key','').encode(), app.KEY.encode()):
        return handler.reply(401,{})
    try:
        result = snapshot(app, hub.hidden_data or hub.locked, now)
    except Exception:
        return handler.reply(503,{})
    if not enabled:
        return handler.reply(404,{})
    if hub.hidden_data or hub.locked:
        for row in result['accounts']:
            row['username']=''
    return handler.reply(200,result)
