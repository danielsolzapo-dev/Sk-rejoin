"""Local Windows account dashboard and authenticated heartbeat receiver."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import secrets
import sys
import threading
import time

import accounts
import update
import windows
import bootstrapper
import optimization
import server_picker
import startup
import bridge_commands
import discord_control
from features.global_fps import Limiter

ASSETS = Path(getattr(sys, "_MEIPASS", Path(__file__).parent))
KEY = accounts.read(accounts.ROOT / "heartbeat-key.json", None) or secrets.token_urlsafe(32)
accounts.write(accounts.ROOT / "heartbeat-key.json", KEY)
ADMIN = secrets.token_urlsafe(32)
TRACKER_KEY = secrets.token_urlsafe(32)
LOCK = threading.RLock()
LIVE = {}
STATUS = {}
BUSY = False
REJOIN = {}
PORT = 49327
HB = None
from heartbeat import monitor as heartbeat_monitor, service as heartbeat_service
from heartbeat.health import Signal, LOST, PAUSE, recent, idle, IDLE
HEARTBEAT_ERROR_CODES = frozenset({277, 279, 273, 769, 770, 771, 773})
RECOVERY_ERROR_CODES = frozenset({277, 279, 773})
MULTI = "Preparando modo de instâncias."
MULTI_HANDLE = None
MULTI_OBSERVED = False
FEATURES = None


def mode_override():
    modes = getattr(FEATURES, 'modes', None)
    return modes.data['override'] if modes else {}


def retry_interval(policy):
    return mode_override().get('delay', policy['delay'])

desktop_ui_path = accounts.ROOT / 'sk-ui.json'

def multi_status():
    if MULTI_OBSERVED:
        return "Múltiplos processos Roblox observados nesta execução. Confira cada conta pelo heartbeat."
    if not MULTI_HANDLE:
        return "Reserva interna indisponível. Tentativas permitidas com launcher externo, até o limite configurado."
    return MULTI


def public_state(*, include_notices=True):
    now = time.monotonic()
    with LOCK:
        profiles = accounts.read(PROFILES, {})
        rows = accounts.accounts()
        if HB:
            HB.profiles=profiles
            HB.block=block_enabled()
            for account in rows:
                uid=account['userId']
                if uid not in HB.known:
                    HB.known.add(uid)
                    HB.signals[uid]=Signal(now)
        for row in rows:
            identity = row["userId"]
            beat = LIVE.get(identity)
            if HB and HB.c['new']:
                row['heartbeat']=HB.signals[identity].summary(now)
            age = round(now - beat["received"]) if beat else None
            policy = REJOIN.get(identity)
            status = STATUS.get(identity, "Pronta")
            if age is not None and age < 20 and not status.startswith("BLOCK ACC"):
                status = "Online"
            elif beat and status in ("Pronta", "Aguardando heartbeat", "Online"):
                status = "Sem sinal"
            next_in = None
            if policy and beat:
                if policy["attempts"] < policy["max_attempts"]:
                    next_in = max(0, round(max(beat["received"] + retry_interval(policy), policy["next"]) - now))
                    if next_in > 0 and (age is None or age >= retry_interval(policy)):
                        status = "Aguardando retry"
            if FEATURES and FEATURES.on('internet') and FEATURES.link.offline and policy:
                next_in=max(0,round(max(policy['next'],(beat or {}).get('received',0)+retry_interval(policy))-FEATURES.link.since))
            if FEATURES and FEATURES.on('causes') and identity in FEATURES.delayed:
                row['cause']=FEATURES.delayed[identity][0][0]
            binding = BINDINGS.get(identity)
            process_open = bool(binding and windows.same_process(*binding))
            if beat and age < 20:
                connection = "Erro " + str(beat["errorCode"]) if beat.get("errorCode") else ("Conectado" if beat.get("readyForBlock") else "Carregando")
            else:
                connection = "Roblox aberto · sem sinal" if process_open else ("Sem sinal" if beat else "Sem sessão")
            diag = dict(BLOCK_DIAG.get(identity, {}))
            diag["nextIn"] = max(0, round(diag.pop("next", 0) - now))
            row.update(connection=connection, processOpen=process_open, block=diag, errorCode=beat.get("errorCode") if beat else None,
                       fpsSupported=beat.get("fpsSupported") if beat else None, jobId=beat.get("jobId", "") if beat else "", status=status, age=age, place=beat["place"] if beat else None,
                       connected=round(now - beat["since"]) if beat and age < 20 else None,
                       profile=profiles.get(str(identity), {}), rejoin=bool(policy),
                       attempts=policy["attempts"] if policy else 0,
                       maxAttempts=policy["max_attempts"] if policy else None, nextIn=next_in)
            if 'heartbeat' in row:
                health=row['heartbeat']
                row['age']=round(health['age']) if health['age'] is not None else None
                row['connected']=round(now-beat['since']) if beat and recent(row) else None
                if not status.startswith('BLOCK ACC') and not row.get('errorCode'):
                    row['connection']=health['state']
                    if status in ('Online','Sem sinal','Pronta','Aguardando heartbeat','Aguardando retry'):
                        row['status']=health['state']
            if idle(identity,sys.modules[__name__]):
                row.update(status=IDLE,connection=IDLE)
                if 'heartbeat' in row:row['heartbeat']['state']=IDLE
        return {"bridgeProtocol": 2, "bridgeCommands": bridge_commands.snapshot(), "machine": machine_status(), "accounts": rows, "vaultNotice": accounts.consume_vault_notice() if include_notices else "", "dataNotice": accounts.consume_json_notice() if include_notices else "", "appVisibility": APP_VISIBILITY, "waiting": WAITING, "busy": BUSY, "version": update.VERSION,
                "startupStatus": STARTUP_STATUS, "rejoin": len(REJOIN), "blockACC": block_enabled(), "economy": bool(accounts.read(SETTINGS, {}).get("economy")), "multi": multi_status(), "repo": accounts.read(ASSETS / "distribution.json", {}).get("repo", "")}

HISTORY = accounts.ROOT / "sk-history.json"
SETTINGS = accounts.ROOT / "sk-settings.json"
QUEUE_CANCEL = threading.Event()
WAITING = 0
PROFILES = accounts.ROOT / "sk-account-profiles.json"
BINDINGS = {}
SERVER_TARGETS = {}
BLOCK_DIAG = {}
STARTUP_CANCEL = threading.Event()
MONITOR_STOP = threading.Event()
STARTUP_STATUS = ""
APP_EXIT = None
DISCORD_CONTROL = None
MACHINE_CACHE = (0, {})
APP_VISIBILITY = "Inicializando"


def startup_sequence():
    settings = accounts.read(SETTINGS, {})
    def log(message):
        global STARTUP_STATUS
        STARTUP_STATUS = message
        record("Inicialização", message)
    def launch_accounts(ids):
        known = {a["userId"] for a in accounts.accounts()}
        profiles = accounts.read(PROFILES, {})
        selected = [i for i in ids if i in known and not (i in BINDINGS and windows.same_process(*BINDINGS[i]))
                    and not (i in LIVE and time.monotonic() - LIVE[i]["received"] < 20)]
        if not selected:
            log("Contas já abertas ou nenhuma conta disponível para iniciar")
            return
        for identity in selected:
            place = profiles.get(str(identity), {}).get("place")
            if type(place) is not int or not 0 < place < 10**16:
                raise ValueError("Salve um perfil com Place ID para cada conta da inicialização.")
        start_job({"ids": selected, "place": profiles[str(selected[0])]["place"], "use_profiles": True})
    try:
        startup.sequence(settings, log, launch_accounts, STARTUP_CANCEL)
    except (ValueError, OSError) as error:
        log("Inicialização interrompida · " + str(error))

def record(identity, event):
    with LOCK:
        entries = accounts.read(HISTORY, [])
        if not isinstance(entries, list):
            raise ValueError("O histórico de atividade tem formato inválido.")
        entries = [entry for entry in entries if isinstance(entry, dict)]
        text = str(identity)
        numeric_id = int(text) if text.isdigit() else None
        account_name = text
        beat = LIVE.get(numeric_id) if numeric_id is not None else None
        try:
            match = next((row for row in accounts.accounts() if row.get("userId") == numeric_id or row.get("username", "").casefold() == text.casefold()), None)
            if match:
                account_name = match.get("username", text)
                numeric_id = match.get("userId", numeric_id)
                beat = LIVE.get(numeric_id, beat)
        except (ValueError, OSError, AttributeError):
            pass
        event_text = str(event)
        lowered = event_text.casefold()
        category = "erro" if (beat and beat.get("errorCode")) or any(word in lowered for word in ("erro", "falh", "indisponível", "block acc", "não foi possível", "não pôde", "recusad", "inválid", "interrompid")) else "heartbeat" if "heartbeat" in lowered or "sinal" in lowered else "ação" if numeric_id is not None else "sistema"
        entries.append({"time": time.strftime("%Y-%m-%d %H:%M:%S"), "unix": time.time(), "account": text,
                        "accountName": account_name, "userId": numeric_id, "event": event_text, "category": category,
                        "jobId": beat.get("jobId", "") if beat else "", "placeId": beat.get("place") if beat else None,
                        "heartbeatAge": max(0, int(time.monotonic() - beat["received"])) if beat else None})
        if FEATURES and FEATURES.on('logs'):
            from features.privacy import safe
            cutoff=time.time()-86400*FEATURES.opts.get('logDays',30)
            entries=[e for e in entries if e.get('unix',0)>=cutoff]
            if FEATURES.logger:FEATURES.logger.info('%s',safe(category))
        accounts.write(HISTORY, entries[-500:])

GLOBAL_FPS = Limiter(accounts.ROOT, accounts.data_home.LOCAL / 'Roblox',
                     lambda text: FEATURES.note(None,text) if FEATURES else record('FPS global',text))

def save_profiles():
    profiles = accounts.read(PROFILES, {})
    for identity, policy in REJOIN.items():
        profiles.setdefault(str(identity), {}).update({key: policy[key] for key in ("place", "delay", "max_attempts", "attempts")})
        profiles[str(identity)]["enabled"] = True
    accounts.write(PROFILES, profiles)


def restore_profiles():
    known = {a["userId"] for a in accounts.accounts()}
    for key, config in accounts.read(PROFILES, {}).items():
        if not str(key).isdigit() or int(key) not in known or not isinstance(config, dict):
            continue
        if config.get("enabled") and all(type(config.get(k)) is int and lo <= config[k] <= hi
                for k, lo, hi in (("place", 1, 10**16-1), ("delay", 10, 3600), ("max_attempts", 1, 20))):
            identity = int(key)
            REJOIN[identity] = {**config, "attempts": max(0, int(config.get("attempts", 0))), "next": 0}
            STATUS[identity] = "Monitoramento restaurado · aguardando novo heartbeat"


def diagnostic():
    checks = []
    def add(status, title, detail, action=""):
        checks.append({"status": status, "title": title, "detail": detail, "action": action})
    add("ok" if os.name == "nt" else "failed", "Windows", "Windows está disponível." if os.name == "nt" else "O aplicativo exige Windows.", "Execute o SK Rejoin em um PC com Windows 10 ou 11." if os.name != "nt" else "")
    add("ok", "Estado do aplicativo", APP_VISIBILITY)
    try:
        count = len(windows.running())
        add("ok" if count else "attention", "Roblox", f"{count} processo(s) detectado(s).", "Abra o Roblox pelo launcher ou pelo site oficial." if not count else "")
    except (ValueError, OSError) as error:
        add("attention", "Processos Roblox", str(error), "Feche e abra o SK Rejoin novamente; confira as permissões do Windows.")
    if os.name == "nt":
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, r"roblox-player\shell\open\command") as key:
                command = winreg.QueryValueEx(key, "")[0]
            good = bool(command)
            add("ok" if good else "failed", "Protocolo Roblox", "Protocolo registrado." if good else "A associação do Roblox está vazia.", "Reinstale ou repare o Roblox pelo instalador oficial." if not good else "")
        except OSError:
            add("failed", "Protocolo Roblox", "A associação roblox-player não foi encontrada.", "Abra um jogo pelo site oficial ou repare a instalação do Roblox.")
    try:
        network = accounts.network_diagnostic()
        from urllib.error import HTTPError, URLError
        from urllib.request import Request, urlopen
        try:
            with urlopen(Request("https://users.roblox.com/", method="HEAD", headers={"User-Agent": "SK-Rejoin-Diagnostics"}), timeout=4):
                pass
            online = True
        except HTTPError:
            online = True  # Uma resposta HTTP, inclusive 403/404, confirma o acesso de rede.
        except (URLError, OSError, TimeoutError):
            online = False
        add("ok" if online else "failed", "Acesso de rede ao Roblox", network + (" A conexão HTTPS respondeu." if online else " Não foi possível completar uma conexão HTTPS."), "Confira internet, VPN, proxy e firewall; tente abrir https://users.roblox.com neste PC." if not online else "")
    except (ValueError, OSError) as error:
        add("attention", "Rede", str(error), "Confira a conexão de internet e as configurações de proxy.")
    try:
        account_rows = accounts.accounts()
        add("ok" if account_rows else "attention", "Contas salvas", f"{len(account_rows)} conta(s) cadastrada(s).", "Adicione uma conta para iniciar o monitoramento." if not account_rows else "")
        now = time.monotonic()
        for account in account_rows:
            identity = account.get("userId")
            beat = LIVE.get(identity)
            age = int(now - beat["received"]) if beat else None
            fresh=recent({'heartbeat':HB.signals[identity].summary(now)}) if HB and HB.c['new'] and identity in HB.signals else age is not None and age<20
            if beat and fresh and beat.get("errorCode"):
                add("failed", f"{account.get('username', identity)} · erro {beat['errorCode']}", f"Heartbeat ativo há {age}s; Place ID {beat.get('place')}.", "Use Reconectar; se persistir, abra Diagnóstico e confira o código de erro.")
            elif beat and fresh:
                add("ok", f"{account.get('username', identity)} · heartbeat", f"Último sinal há {age}s · servidor {beat.get('jobId') or 'não informado'}.")
            elif identity in REJOIN:
                policy = REJOIN[identity]
                wait = max(0, int(policy.get("next", 0) - now))
                exhausted = policy.get("attempts", 0) >= policy.get("max_attempts", 1)
                add("attention" if not exhausted else "failed", f"{account.get('username', identity)} · reconexão", f"Sem heartbeat recente; tentativas {policy.get('attempts', 0)}/{policy.get('max_attempts', 0)}.", "Reative a reconexão no perfil da conta." if exhausted else f"Aguarde {wait}s ou confira se o heartbeat está configurado.")
            else:
                add("attention", f"{account.get('username', identity)} · heartbeat", "Ainda não há heartbeat recente nesta execução.", "Abra o Roblox com esta conta e configure o script de heartbeat.")
    except (ValueError, OSError) as error:
        add("failed", "Dados locais", str(error), "Confira os arquivos de dados do SK Rejoin; arquivos danificados são preservados para recuperação.")
    add("ok", "Reconexão automática", "O monitoramento funciona enquanto o SK Rejoin permanece aberto ou na bandeja.")
    for row in accounts.auth_diagnostics():
        ok = bool(row.get("sessionValid") and row.get("ticketIssued"))
        add("ok" if ok else "attention", f"Autenticação · {row.get('account', 'conta')}", f"Etapa {row.get('stage', '—')} · ticket HTTP {row.get('ticketHTTP', '—')} · enviado ao launcher: {'sim' if row.get('handedOff') else 'não'}. {row.get('message', '')}", "Entre novamente pelo fluxo de login oficial se a sessão estiver inválida.")
    if HB:
        snap=HB.snapshot()
        add('ok' if snap['running'] else 'failed','Serviço Heartbeat',f"127.0.0.1:{PORT} · {snap['rejected']} rejeitados")
        for uid,item in snap['rows'].items():
            flags=(' · pareamento inválido' if item['invalid'] else '')+(' · servidores conflitantes' if item['conflict'] else '')
            add('attention' if flags or item['state']==LOST else 'ok','Sinal '+uid,
                item['state']+' · '+('sem amostra' if item['age'] is None else str(item['age'])+' s')+flags)
    return checks


def block_enabled():
    return accounts.read(SETTINGS, {}).get("blockACC") is True


def active_jobs(identity, place):
    now = time.monotonic()
    occupied = set()
    for other, beat in LIVE.items():
        fresh = now - beat["received"] < max(120, REJOIN.get(other, {}).get("delay", 20))
        if other != identity and beat["place"] == place and fresh:
            if not beat.get("jobId"):
                raise ValueError("BLOCK ACC: atualize o heartbeat das contas abertas para informar o servidor.")
            occupied.add(beat["jobId"])
    for other, target in SERVER_TARGETS.items():
        if other != identity and target["place"] == place and target["expires"] > now:
            occupied.add(target["jobId"])
    return occupied


def choose_server(identity, place, excluded=()):
    with LOCK:
        active_jobs(identity, place)
    options = server_picker.candidates(place)
    with LOCK:
        occupied = active_jobs(identity, place)
        for job in options:
            if job not in occupied and job not in excluded:
                SERVER_TARGETS[identity] = {"place": place, "jobId": job, "expires": time.monotonic() + 180}
                return job
    raise ValueError("BLOCK ACC: nenhum servidor diferente disponível na consulta. Tente novamente depois.")


def server_confirmed(identity, beat):
    """Confirm the observed server after normal matchmaking or relocation."""
    if not block_enabled():
        return True
    if not beat.get("jobId"):
        return False
    try:
        return beat["jobId"] not in active_jobs(identity, beat["place"])
    except ValueError:
        return False


def collision_action(identity):
    if not block_enabled():
        return {}
    with LOCK:
        beat = LIVE[identity]
        if not beat.get("jobId"):
            return {}
        members = [(other_beat.get("joined", other_beat["since"]), other) for other, other_beat in LIVE.items()
                   if other_beat["place"] == beat["place"] and other_beat.get("jobId") == beat["jobId"]
                   and time.monotonic() - other_beat["received"] < 35]
        if len(members) < 2 or min(members)[1] == identity:
            BLOCK_DIAG.pop(identity, None)
            if STATUS.get(identity, "").startswith("BLOCK ACC"):
                STATUS[identity] = "Online"
            return {}
        keeper = min(members)[1]
        BLOCK_DIAG[identity] = {"conflictUserId": keeper, "current": beat["jobId"],
                                "target": SERVER_TARGETS.get(identity, {}).get("jobId", ""),
                                "next": time.monotonic() + max(0, 10 - (time.monotonic() - beat.get("joined", beat["since"])))}
        if not beat.get("readyForBlock") or time.monotonic() - beat.get("joined", beat["since"]) < 10:
            STATUS[identity] = "BLOCK ACC · aguardando jogo carregado e 10 s de conexão"
            return {}
        place = beat["place"]
        if beat.get("retryIn", 0) > 0:
            BLOCK_DIAG[identity]["next"] = time.monotonic() + beat["retryIn"]
            STATUS[identity] = "BLOCK ACC · aguardando próxima tentativa"
            return {}
        failed = beat.get("failedJobId", "")
        STATUS[identity] = "BLOCK ACC · procurando outro servidor"
    try:
        job = choose_server(identity, place, excluded={failed} if failed else ())
        with LOCK:
            if not block_enabled():
                SERVER_TARGETS.pop(identity, None)
                return {}
            STATUS[identity] = "BLOCK ACC · troca de servidor solicitada"
            BLOCK_DIAG[identity].update(target=job, next=time.monotonic() + 15)
        return {"relocate": {"placeId": place, "jobId": job}}
    except (ValueError, OSError):
        with LOCK:
            STATUS[identity] = "BLOCK ACC · aguardando outro servidor para rejoin"
            BLOCK_DIAG.setdefault(identity, {}).update(next=time.monotonic() + 15)
        return {"retry": True}


def wait_new_pid(before):
    deadline = time.monotonic() + 50
    while time.monotonic() < deadline and not QUEUE_CANCEL.is_set():
        new = windows.running() - before
        if len(new) == 1:
            return new.pop()
        if len(new) > 1:
            raise ValueError("Vários processos do Roblox surgiram ao mesmo tempo. Instância não identificada.")
        QUEUE_CANCEL.wait(.5)
    if QUEUE_CANCEL.is_set():
        raise ValueError("Fila cancelada.")
    raise ValueError("Windows recebeu o pedido, mas nenhum novo processo Roblox apareceu em 50 s.")

def start_job(value, *, remember_place=True):
    global BUSY, WAITING
    with LOCK:
        if BUSY:
            raise ValueError("Aguarde ou cancele a fila atual.")
        ids, place = value.get("ids"), value.get("place")
        if not isinstance(ids, list) or not 1 <= len(ids) <= 100 or any(type(i) is not int for i in ids):
            raise ValueError("Selecione até 100 contas.")
        if type(place) is not int or not 0 < place < 10**16:
            raise ValueError("Informe um Place ID válido.")
        settings = {"limit": 2, "width": 320, "height": 240, **accounts.read(SETTINGS, {})}
        for key, minimum, maximum in (("limit", 1, 20), ("width", 160, 1920), ("height", 120, 1080)):
            number = value.get(key, settings[key])
            if type(number) is not int or not minimum <= number <= maximum:
                raise ValueError("Confira o limite e as dimensões da janela.")
            settings[key] = number
        rows = {a["userId"]: a for a in accounts.accounts()}
        targets = [rows[i] for i in dict.fromkeys(ids) if i in rows]
        if not targets:
            raise ValueError("Selecione contas cadastradas.")
        if remember_place:
            settings["place"] = place
        accounts.write(SETTINGS, settings)
        if not MULTI_HANDLE:
            record("Multi Roblox", "Reserva interna indisponível. Tentando a abertura com o launcher registrado no Windows.")
        QUEUE_CANCEL.clear()
        # Store a generation marker for automatic opens only.
        guard=value.get('_heartbeatGuard') if not remember_place and HB and HB.c['new'] else None
        BUSY = True
        WAITING = len(targets)
        if FEATURES:FEATURES.queue=[row['userId'] for row in targets]

    def run():
        global BUSY, WAITING, MULTI_OBSERVED
        from features.connection import Pending
        pending=Pending()
        connection=getattr(FEATURES,'connection',None)
        automatic=not remember_place
        dispatched=False
        def eligible(uid):
            if automatic and connection and (connection.paused(uid) or uid not in REJOIN):return False
            if guard is None:return True
            with LOCK:
                signal=HB.signals.get(uid)
                return bool(signal and signal.state==LOST and signal.total==guard and not signal.good
                    and uid in REJOIN and uid not in HB.paused and uid not in HB.invalid and not signal.conflict
                    and time.monotonic()>=max(signal.safe,HB.safe) and HB.c['new'] and HB.service.running
                    and not (FEATURES and FEATURES.on('internet') and FEATURES.link.blocked()))
        def before_open():
            nonlocal dispatched
            if QUEUE_CANCEL.is_set() or not eligible(identity):return False
            GLOBAL_FPS.before_open()
            with LOCK:
                if QUEUE_CANCEL.is_set() or not eligible(identity):return False
                if job and block_enabled():return False
                if connection and connection.remaining(time.monotonic())>0:return False
                if HB and HB.c['new']:
                    HB.signals[identity]=Signal(time.monotonic())
                    HB.paused.discard(identity)
                dispatched=True
                if connection:
                    connection.closed.pop(identity,None)
                    connection.sent(identity,job)
                return True
        def confirm(row,identity,pid,profile,target_place,sent_at,previous_session,requested):
            dimensions = profile if value.get("use_profiles", True) else {}
            dimensions = mode_override() or dimensions
            size = windows.compact(pid, dimensions.get("width", settings["width"]), dimensions.get("height", settings["height"]), time.monotonic() + 15)
            if getattr(FEATURES, 'modes', None):
                FEATURES.io.submit(FEATURES.modes.after_open)
            with LOCK:
                STATUS[identity] = "Aguardando heartbeat"
            record(row["username"], f"Janela medida em {size[0]} × {size[1]} px" if size else "Janela compacta não confirmada")
            deadline = time.monotonic() + (90 if block_enabled() else 30)
            confirmed = False
            while time.monotonic() < deadline and not QUEUE_CANCEL.is_set():
                with LOCK:
                    beat = LIVE.get(identity)
                    confirmed = bool(beat and beat["received"] >= sent_at and beat["place"] == target_place and beat["session"] != previous_session and
                                     (not requested or not beat.get('errorCode') and beat.get('failedJobId')!=requested) and
                                     server_confirmed(identity, beat))
                if confirmed:
                    break
                if requested and beat and beat['received']>=sent_at and (beat.get('errorCode') or beat.get('failedJobId')==requested):
                    record(row['username'],'Servidor anterior não confirmado · sinal de falha recebido')
                    return False
                if requested and pid not in windows.running():break
                QUEUE_CANCEL.wait(.5)
            if confirmed:
                with LOCK:
                    STATUS[identity] = "Online"
                if connection:connection.attempts.pop(identity,None)
                record(row["username"], "Nova sessão confirmada pelo heartbeat")
                if requested:
                    actual=beat.get("jobId")
                    record(row["username"],"Retorno ao mesmo servidor confirmado" if actual==requested else
                           "Cliente entrou em outro servidor" if actual else "Servidor não identificado pelo sinal")
            if not confirmed:
                if block_enabled() and not QUEUE_CANCEL.is_set():
                    message = "BLOCK ACC: servidor não confirmado. Atualize o heartbeat e confira a conta."
                    QUEUE_CANCEL.set()
                elif QUEUE_CANCEL.is_set():
                    message = "Fila cancelada"
                elif pid in windows.running():
                    message = "Roblox aberto, mas sem heartbeat confirmado"
                else:
                    message = "Roblox encerrou antes de confirmar o heartbeat"
                with LOCK:
                    STATUS[identity] = message
                record(row["username"], message)
            return confirmed

        def background(*args):
            try:confirm(*args)
            except (ValueError,OSError):
                with LOCK:STATUS[args[1]]="Falha ao verificar a janela"
                record(args[0]['username'],"Falha ao verificar a janela")

        try:
            for row in targets:
                identity = row["userId"]
                slots=connection.data['slots'] if connection and not block_enabled() and not automatic else 1
                if not pending.admit(slots,QUEUE_CANCEL):break
                if not eligible(identity):break
                while FEATURES and FEATURES.on('internet') and FEATURES.link.blocked():
                    if QUEUE_CANCEL.wait(.5):break
                if FEATURES and identity in FEATURES.queue:FEATURES.queue.remove(identity)
                if QUEUE_CANCEL.is_set():
                    break
                with LOCK:
                    STATUS[identity] = "Na fila"
                binding = BINDINGS.get(identity)
                if not eligible(identity):break
                prior=LIVE.get(identity)
                if connection:
                    if automatic and not prior:
                        prior=connection.retry_target(identity,REJOIN.get(identity))
                    else:
                        connection.closed.pop(identity,None)
                if value.get("recover"):
                    if binding and windows.same_process(*binding):
                        windows.close_bound(*binding)
                        deadline = time.monotonic() + 10
                        while windows.same_process(*binding) and time.monotonic() < deadline:
                            if QUEUE_CANCEL.wait(.25):
                                return
                        if windows.same_process(*binding):
                            raise ValueError("A janela anterior ainda está encerrando. Tente novamente.")
                    elif LIVE.get(identity) and time.monotonic() - LIVE[identity]["received"] < 20 and not binding:
                        raise ValueError("Conta sem PID vinculado. Feche apenas essa janela e abra pelo SK Rejoin.")
                    with LOCK:
                        BINDINGS.pop(identity, None)
                        LIVE.pop(identity, None)
                        SERVER_TARGETS.pop(identity, None)
                        BLOCK_DIAG.pop(identity, None)
                    record(row["username"], "Rejoin da janela vinculada solicitado")
                limit = settings["limit"]
                while len(windows.running()) >= limit:
                    if not eligible(identity):return
                    with LOCK:
                        STATUS[identity] = f"Limite configurado atingido ({limit} instâncias)"
                    if QUEUE_CANCEL.wait(1):
                        return
                if QUEUE_CANCEL.is_set():
                    return
                with LOCK:
                    STATUS[identity] = "Abrindo"
                    WAITING -= 1
                    previous_session = (prior or {}).get('session')
                binding = BINDINGS.get(identity)
                if binding and windows.same_process(*binding):
                    with LOCK:
                        STATUS[identity] = "Instância anterior ainda aberta · confira antes de abrir novamente"
                    continue
                profile = accounts.read(PROFILES, {}).get(str(identity), {})
                target_place = profile.get("place", place) if remember_place and value.get("use_profiles") else place
                if type(target_place) is not int or not 0 < target_place < 10**16:
                    raise ValueError("Destino salvo inválido. Reconfigure a conta.")
                if not eligible(identity):continue
                reconnect=automatic or value.get("recover")
                preferred=connection.preferred(identity,target_place,prior,block_enabled()) if connection and reconnect else ""
                with LOCK:
                    SERVER_TARGETS.pop(identity,None)
                while True:
                    if connection:
                        while connection.remaining(time.monotonic())>0:
                            if not eligible(identity) or QUEUE_CANCEL.wait(min(.5,connection.remaining(time.monotonic()))):return
                    if QUEUE_CANCEL.is_set() or not eligible(identity):return
                    job=connection.route(identity,preferred) if preferred and not block_enabled() else ""
                    if automatic and REJOIN.get(identity,{}).get('attempts',0)>=REJOIN.get(identity,{}).get('max_attempts',3):
                        job=""
                    if reconnect:
                        record(row["username"], "Reconexão · prioridade ao mesmo servidor" if job else "Reconexão · entrada normal")
                    before=windows.running()
                    if len(before)>=limit:
                        if QUEUE_CANCEL.wait(.5):return
                        continue
                    sent_at=time.monotonic()
                    record(row["username"], "Abertura solicitada")
                    try:
                        accounts.launch(row["username"], target_place, job=job, before_open=before_open)
                        pid = wait_new_pid(before)
                        BINDINGS[identity] = (pid, windows.process_stamp(pid))
                        if before:
                            for _ in range(3):
                                if QUEUE_CANCEL.wait(1):
                                    break
                            current = windows.running()
                            if pid in current and before.intersection(current):
                                MULTI_OBSERVED = True
                                record(row["username"], "Novo processo e instância anterior presentes · multi observado")
                            else:
                                record(row["username"], "Abertura enviada; múltiplas instâncias não confirmadas")
                    except (ValueError,OSError) as error:
                        with LOCK:STATUS[identity]=str(error)
                        record(row["username"],str(error))
                        return
                    args=(row,identity,pid,profile,target_place,sent_at,previous_session,job)
                    if slots>1 and not job and not block_enabled():
                        task=threading.Thread(target=background,args=args,daemon=True)
                        task.start()
                        pending.tasks.append(task)
                        break
                    ok=confirm(*args)
                    # Never replace a live process, an ambiguous handoff or a newly received heartbeat.
                    if ok or not job or QUEUE_CANCEL.is_set() or block_enabled():break
                    with LOCK:
                        latest=LIVE.get(identity)
                        if (latest and latest['received']>=sent_at) or pid in windows.running():break
                        if BINDINGS.get(identity,(None,))[0]!=pid:break
                        if automatic:
                            # Keep routing metadata only. Never fabricate a signal or bypass the watcher.
                            if identity in REJOIN and not latest:
                                connection.closed[identity]=(REJOIN[identity],dict(place=target_place,jobId=job))
                            break
                        BINDINGS.pop(identity,None)
                    record(row["username"],"Instância encerrou sem sinal · próxima tentativa")

        except (ValueError, OSError) as error:
            record("Fila", str(error))
        finally:
            pending.finish()
            with LOCK:
                for row in targets:
                    if STATUS.get(row["userId"], "").startswith(("Na fila", "Limite configurado")):
                        STATUS[row["userId"]] = "Pronta"
                if not remember_place:
                    for row in targets:
                        policy = REJOIN.get(row["userId"])
                        if policy and not dispatched and (guard is not None or (connection and connection.paused(row['userId']))):
                            policy['attempts']=max(0,policy['attempts']-1)
                            policy['next']=time.monotonic()+retry_interval(policy)
                            if HB:HB.event(row['userId'],'Abertura não iniciada · tentativa devolvida')
                            try:save_profiles()
                            except (ValueError,OSError):
                                if HB:HB.event(None,'Falha ao salvar tentativas')
                        elif policy:
                            policy["next"] = time.monotonic() + min(3600, retry_interval(policy) * 2 ** min(max(0, policy["attempts"] - 1), 10))
                WAITING = 0
                if FEATURES:FEATURES.queue=[]
                BUSY = False
    threading.Thread(target=run, daemon=True).start()


def save_account_profile(value):
    ids = value.get("ids")
    if not isinstance(ids, list) or not ids or len(ids) > 100 or any(type(i) is not int for i in ids):
        raise ValueError("Selecione contas cadastradas.")
    limits = (("place", 1, 10**16-1), ("delay", 10, 3600), ("max_attempts", 1, 20),
              ("width", 160, 1920), ("height", 120, 1080), ("fps", 1, 240))
    profile = {}
    if "rejoin" in value and type(value["rejoin"]) is not bool:
        raise ValueError("Opção de reconexão inválida.")
    for key, lo, hi in limits:
        number = value.get(key)
        if type(number) is not int or not lo <= number <= hi:
            raise ValueError("Confira os valores do perfil.")
        profile[key] = number
    with LOCK:
        if BUSY:
            raise ValueError("Aguarde a fila terminar antes de salvar perfis.")
        profiles = accounts.read(PROFILES, {})
        known = {a["userId"] for a in accounts.accounts()}
        if not set(ids) <= known:
            raise ValueError("Conta não cadastrada.")
        for identity in ids:
            profiles.setdefault(str(identity), {}).update(profile)
            if identity in REJOIN:
                REJOIN[identity].update({k: profile[k] for k in ("place", "delay", "max_attempts")})
            if "rejoin" in value:
                profiles[str(identity)]["enabled"] = value["rejoin"]
                if HB:HB.pause(identity,not value['rejoin'])
                if value["rejoin"]:
                    REJOIN[identity] = {**profile, "attempts": 0, "next": 0}
                else:
                    REJOIN.pop(identity, None)
        accounts.write(PROFILES, profiles)
        if HB:HB.profiles=profiles
    return {"message": "Perfil salvo para as contas selecionadas."}

def machine_status():
    global MACHINE_CACHE
    now = time.monotonic()
    if now - MACHINE_CACHE[0] < 5:
        return MACHINE_CACHE[1]
    settings = accounts.read(SETTINGS, {})
    web = bootstrapper.state()
    result = {"webLauncherConfigured": web.get("installed") is True,
              "webLauncherRunning": False, "executorConfigured": bool(settings.get("companionPath")),
              "executorRunning": False, "startupStatus": STARTUP_STATUS}
    if os.name == "nt":
        try:
            result["webLauncherRunning"] = bool(web.get("path") and windows.executable_running(web["path"]))
            result["executorRunning"] = bool(settings.get("companionPath") and windows.executable_running(settings["companionPath"]))
        except (ValueError, OSError):
            pass
    MACHINE_CACHE = (now, result)
    return result


def execute_unified(value):
    action = value["action"]
    payload = value.get("payload", {})
    if not isinstance(payload, dict):
        raise ValueError("Dados do comando inválidos.")
    if action == "diagnostic":
        return {"message": "Diagnóstico concluído.", "checks": diagnostic()}
    if action in ("update_check", "update_install"):
        if BUSY or startup.SEQUENCE_LOCK.locked():
            raise ValueError("Aguarde a fila e a preparação deste PC.")
        repo = accounts.read(ASSETS / "distribution.json", {}).get("repo", "")
        info, newer = update.manifest(repo)
        if action == "update_check" or not newer:
            return {"message": "Atualização disponível." if newer else "APP atualizado.", "version": update.VERSION, "available": info["version"]}
        if APP_EXIT is None:
            raise ValueError("Atualização remota requer o APP .exe em execução.")
        update.install(repo)
        threading.Timer(2, APP_EXIT).start()
        return {"message": "Instalação enviada. Aguarde o APP reiniciar e confira a versão.", "available": info["version"]}
    if BUSY or startup.SEQUENCE_LOCK.locked():
        raise ValueError("Aguarde a fila ou a preparação atual deste PC.")
    if action == "prepare":
        STARTUP_CANCEL.clear()
        startup_sequence()
        if STARTUP_STATUS.startswith("Inicialização interrompida"):
            raise ValueError(STARTUP_STATUS)
        return {"message": "Sequência de preparação executada. Consulte a fila de contas do APP.", "stage": STARTUP_STATUS}
    ids = payload.get("ids")
    known = {row["userId"] for row in accounts.accounts()}
    if not isinstance(ids, list) or not ids or len(ids) > 100 or any(type(i) is not int or i not in known for i in ids):
        raise ValueError("Selecione contas salvas neste PC.")
    ids = list(dict.fromkeys(ids))
    if action == "profile":
        return save_account_profile(payload)
    if action == "close":
        # Validate every selected identity before closing any process.
        for identity in ids:
            binding = BINDINGS.get(identity)
            if not binding and LIVE.get(identity) and time.monotonic() - LIVE[identity]["received"] < 20:
                raise ValueError("Conta sem PID seguro. Abra a conta pelo SK Rejoin para controlar a janela.")
        for identity in ids:
            binding = BINDINGS.get(identity)
            if binding and windows.same_process(*binding):
                windows.close_bound(*binding)
            with LOCK:
                REJOIN.pop(identity, None)
                profiles = accounts.read(PROFILES, {})
                profiles.setdefault(str(identity), {})["enabled"] = False
                accounts.write(PROFILES, profiles)
                LIVE.pop(identity, None)
                BINDINGS.pop(identity, None)
                SERVER_TARGETS.pop(identity, None)
                BLOCK_DIAG.pop(identity, None)
                STATUS[identity] = "Fechada pelo painel"
            record(str(identity), "Janela fechada pelo Tracker")
        return {"message": "Fechamento executado para as contas selecionadas."}
    profiles = accounts.read(PROFILES, {})
    place = payload.get("place")
    use_profiles = place is None
    if use_profiles:
        if any(type(profiles.get(str(i), {}).get("place")) is not int for i in ids):
            raise ValueError("Salve o Place ID no perfil de cada conta ou informe um destino.")
        place = profiles[str(ids[0])]["place"]
    if type(place) is not int or not 0 < place < 10**16:
        raise ValueError("Place ID inválido.")
    before = {i: LIVE.get(i, {}).get("session") for i in ids}
    sent = time.monotonic()
    start_job({"ids": ids, "place": place, "use_profiles": use_profiles, "recover": action == "reconnect"})
    deadline = sent + 600
    while BUSY and time.monotonic() < deadline:
        time.sleep(.5)
    if BUSY:
        raise ValueError("A fila continua em andamento. Confira o APP antes de repetir.")
    with LOCK:
        confirmed = [i for i in ids if LIVE.get(i, {}).get("received", 0) >= sent
                     and LIVE[i].get("session") != before[i] and time.monotonic() - LIVE[i]["received"] < 20]
    if len(confirmed) != len(ids):
        raise ValueError("Abertura não confirmada para todas as contas. " + " / ".join(STATUS.get(i, "") for i in ids if i not in confirmed)[:260])
    return {"message": "Nova conexão confirmada pelo Heartbeat para as contas selecionadas."}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, code, value, mime="application/json"):
        data = json.dumps(value, ensure_ascii=False).encode() if mime == "application/json" else value
        self.send_response(code)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def local(self):
        return self.headers.get("Host") == f"127.0.0.1:{PORT}" and self.headers.get("Origin") in (None, f"http://127.0.0.1:{PORT}")

    def do_GET(self):
        if self.path.startswith("/bloxtracker/"):
            import tracker_read, sys
            return tracker_read.serve(self, sys.modules[__name__])
        self.reply(404, {"error": "Rota indisponível."})

    def do_POST(self):
        if not self.local():
            return self.reply(403, {"error": "Origem inválida."})
        expected = KEY if self.path == "/heartbeat" else TRACKER_KEY if self.path in ("/tracker/state", "/tracker/reconnect", "/tracker/command") else ADMIN
        given=self.headers.get("X-Heartbeat-Key" if self.path == "/heartbeat" else "X-Rejoin-Key", "")
        if not secrets.compare_digest(given.encode(),expected.encode()):
            if HB and self.path=="/heartbeat":
                return self.reply(*HB.reject(None,'autenticação',401))
            return self.reply(401, {"error": "Chave inválida."})
        self.path = {"/tracker/state": "/state", "/tracker/reconnect": "/reconnect"}.get(self.path, self.path)
        if self.path=="/heartbeat":
            if not HB:return self.reply(503,{'error':'Serviço iniciando.'})
            try:
                value=heartbeat_monitor.parse(self)
                if HB.probe and value.get('probe')==HB.probe:
                    heartbeat_monitor.validate(value,server_picker.JOB)
                    return self.reply(200,{'ok':True,'probe':True})
                result=HB.accept(value,self.headers.get('X-Heartbeat-Token',''))
            except (ValueError,TypeError,RecursionError,OverflowError,OSError):
                result=HB.reject()
            return self.reply(*result)
        try:
            self.connection.settimeout(5)
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 900000:
                raise ValueError("Pedido acima do limite.")
            value = json.loads(self.rfile.read(length))
            if not isinstance(value, dict):
                raise ValueError("Pedido inválido.")
            if self.path == "/tracker/command":
                return self.reply(200, bridge_commands.submit(value, execute_unified))
            if self.path == "/startup":
                with LOCK:
                    settings = accounts.read(SETTINGS, {})
                    if value.get("action") == "sequence":
                        if startup.SEQUENCE_LOCK.locked() or BUSY:
                            raise ValueError("Aguarde a sequência ou a fila atual.")
                        STARTUP_CANCEL.clear()
                        threading.Thread(target=startup_sequence, daemon=True).start()
                        return self.reply(200, {"message": "Sequência iniciada. Acompanhe o estado no painel."})
                    if value.get("action") == "cancel":
                        STARTUP_CANCEL.set()
                        return self.reply(200, {"message": "Sequência cancelada. Programas já abertos continuam disponíveis."})
                    if value.get("action") == "open":
                        return self.reply(200, {"message": startup.launch(settings)})
                    enabled = value.get("startWithWindows")
                    companion = value.get("companionEnabled")
                    if type(enabled) is not bool or type(companion) is not bool:
                        raise ValueError("Configuração de inicialização inválida.")
                    path = startup.executable(value.get("companionPath", ""))
                    if companion and not path:
                        raise ValueError("Escolha o aplicativo que será aberto junto.")
                    if startup.SEQUENCE_LOCK.locked():
                        raise ValueError("Cancele a sequência antes de alterar a inicialização.")
                    extra = {}
                    for key in ("startupWebLauncher", "startupAccounts"):
                        extra[key] = value.get(key, settings.get(key, False))
                        if type(extra[key]) is not bool:
                            raise ValueError("Opção de inicialização inválida.")
                    for key, default in (("webLauncherDelay", 10), ("executorDelay", 20)):
                        extra[key] = value.get(key, settings.get(key, default))
                        if type(extra[key]) is not int or not 1 <= extra[key] <= 180:
                            raise ValueError("Use esperas de 1 a 180 segundos.")
                    ids = value.get("startupAccountIds", settings.get("startupAccountIds", []))
                    known = {a["userId"] for a in accounts.accounts()}
                    if not isinstance(ids, list) or len(ids) > 100 or any(type(i) is not int or i not in known for i in ids):
                        raise ValueError("Confira as contas de inicialização.")
                    if extra["startupAccounts"]:
                        profiles = accounts.read(PROFILES, {})
                        if not ids or any(type(profiles.get(str(i), {}).get("place")) is not int for i in ids):
                            raise ValueError("Selecione as contas e salve seus perfis com Place ID primeiro.")
                    extra["startupAccountIds"] = list(dict.fromkeys(ids))
                    startup.set_enabled(enabled)
                    settings.update(startWithWindows=enabled, companionEnabled=companion, companionPath=path)
                    settings.update(extra)
                    accounts.write(SETTINGS, settings)
                return self.reply(200, {"message": "Configurações de inicialização salvas."})
            if self.path == "/profile":
                return self.reply(200, save_account_profile(value))
            if self.path == "/optimization":
                with LOCK:
                    if BUSY or windows.running():
                        raise ValueError("Cancele a fila e feche os Roblox antes de alterar o perfil gráfico.")
                    action = value.get("action")
                    if action == "apply":
                        folder = value.get("folder", "")
                        if not isinstance(folder, str) or len(folder) > 2048:
                            raise ValueError("Pasta da instalação inválida.")
                        result = optimization.apply(folder, value.get("fps", 10))
                    elif action == "restore":
                        result = optimization.restore()
                    else:
                        raise ValueError("Ação de otimização inválida.")
                    settings = accounts.read(SETTINGS, {})
                    settings["economy"] = action == "apply"
                    settings["optimizationFolder"] = result["folder"]
                    accounts.write(SETTINGS, settings)
                return self.reply(200, result)
            if self.path == "/block-acc":
                enabled = value.get("enabled")
                if type(enabled) is not bool:
                    raise ValueError("Estado do BLOCK ACC inválido.")
                with LOCK:
                    if BUSY:
                        raise ValueError("Cancele a fila antes de mudar BLOCK ACC.")
                    settings = accounts.read(SETTINGS, {})
                    settings["blockACC"] = enabled
                    accounts.write(SETTINGS, settings)
                    if HB:
                        HB.block=enabled
                        if not enabled:HB.moves.clear()
                    if not enabled:
                        SERVER_TARGETS.clear()
                        BLOCK_DIAG.clear()
                        for identity, status in list(STATUS.items()):
                            if status.startswith("BLOCK ACC"):
                                STATUS[identity] = "Pronta"
                return self.reply(200, {"enabled": enabled})
            if self.path == "/bootstrapper":
                action = value.get("action", "state")
                if action == "state":
                    result = bootstrapper.state()
                elif action == "check":
                    result = {**bootstrapper.state(), "available": bootstrapper.release()}
                elif action == "download":
                    result = bootstrapper.download()
                elif action == "select":
                    result = bootstrapper.select(value.get("path"))
                elif action == "open":
                    if BUSY:
                        raise ValueError("Cancele a fila de abertura antes de abrir o WebLauncher.")
                    result = bootstrapper.open_tool()
                else:
                    raise ValueError("Ação do WebLauncher inválida.")
                return self.reply(200, result)
            if self.path == "/close":
                return self.reply(200, execute_unified({"action":"close","payload":value}))
            if self.path == "/auth-check":
                identity = value.get("id")
                if type(identity) is not int:
                    raise ValueError("Selecione uma conta cadastrada.")
                row = next((row for row in accounts.accounts() if row["userId"] == identity), None)
                if not row:
                    raise ValueError("Conta não cadastrada neste PC.")
                return self.reply(200, {"result": accounts.check_launch_auth(row["username"], value.get("place"))})
            if self.path == "/diagnostic":
                return self.reply(200, {"checks": diagnostic()})
            if self.path == "/state":
                return self.reply(200, public_state())
            if self.path == "/script":
                script = (ASSETS / "heartbeat.luau").read_text(encoding="utf-8")
                return self.reply(200, {"script": script.replace("__HEARTBEAT_URL__", f"http://127.0.0.1:{PORT}/heartbeat").replace("__HEARTBEAT_KEY__", KEY)})
            if self.path == "/import":
                lines = value.get("cookies", "").splitlines()
                cookies = [line.strip().removeprefix(".ROBLOSECURITY=") for line in lines if line.strip()]
                if not 1 <= len(cookies) <= 100:
                    raise ValueError("Cole de 1 a 100 sessões, uma por linha.")
                results = []
                for index, cookie in enumerate(dict.fromkeys(cookies), 1):
                    try:
                        row = accounts.save_session(cookie)
                        if HB:HB.reload()
                        results.append(f"Linha {index} · {row['username']} adicionada")
                    except ValueError as error:
                        results.append(f"Linha {index} · {error}")
                return self.reply(200, {"results": results})
            if self.path == "/history":
                entries = accounts.read(HISTORY, [])
                if not isinstance(entries, list):
                    raise ValueError("O histórico de atividade está inválido.")
                entries = [entry for entry in entries if isinstance(entry, dict)]
                account = str(value.get("account", "")).casefold().strip()
                category = str(value.get("category", "todos")).casefold().strip()
                query = str(value.get("query", "")).casefold().strip()[:120]
                if account:
                    entries = [entry for entry in entries if str(entry.get("userId", "")) == account or account in str(entry.get("accountName", entry.get("account", ""))).casefold()]
                if category and category != "todos":
                    entries = [entry for entry in entries if str(entry.get("category", "ação")).casefold() == category]
                if query:
                    entries = [entry for entry in entries if query in json.dumps(entry, ensure_ascii=False).casefold()]
                return self.reply(200, {"entries": entries[-500:]})
            if self.path == "/cancel":
                QUEUE_CANCEL.set()
                return self.reply(200, {"ok": True})
            if self.path in ("/launch", "/reconnect"):
                if self.path == "/reconnect":
                    value["recover"] = True
                start_job(value)
                return self.reply(200, {"ok": True})
            if self.path == "/remove":
                ids = value.get("ids")
                if not isinstance(ids, list) or not 1 <= len(ids) <= 100 or any(type(i) is not int for i in ids):
                    raise ValueError("Seleção inválida.")
                with LOCK:
                    if BUSY:
                        raise ValueError("Aguarde a fila terminar.")
                    accounts.remove_accounts(ids)
                    if HB:
                        for uid in ids:HB.forget(uid)
                    for identity in ids:
                        for mapping in (LIVE, REJOIN, STATUS, BINDINGS, SERVER_TARGETS, BLOCK_DIAG):
                            mapping.pop(identity, None)
                        profiles = accounts.read(PROFILES, {})
                        profiles.pop(str(identity), None)
                        accounts.write(PROFILES, profiles)
                return self.reply(200, {"ok": True})
            if self.path == "/rejoin":
                ids, place = value.get("ids"), value.get("place")
                if not isinstance(ids, list) or len(ids) > 100 or any(type(i) is not int for i in ids):
                    raise ValueError("Seleção inválida.")
                if ids and (type(place) is not int or not 0 < place < 10**16):
                    raise ValueError("Informe um Place ID válido.")
                delay = value.get("rejoin_delay", 20)
                maximum = value.get("max_attempts", 3)
                if ids and (type(delay) is not int or not 10 <= delay <= 3600):
                    raise ValueError("Informe entre 10 e 3600 segundos sem sinal.")
                if ids and (type(maximum) is not int or not 1 <= maximum <= 20):
                    raise ValueError("Use de 1 a 20 tentativas.")
                known = {a["userId"] for a in accounts.accounts()}
                with LOCK:
                    profiles = accounts.read(PROFILES, {})
                    if not ids:
                        for config in profiles.values():
                            config["enabled"] = False
                        if HB:
                            for uid in REJOIN:HB.pause(uid,True)
                        REJOIN.clear()
                    else:
                        if not value.get("disable"):
                            settings = accounts.read(SETTINGS, {})
                            settings.update(place=place, rejoin_delay=delay, max_attempts=maximum)
                            accounts.write(SETTINGS, settings)
                        for identity in ids:
                            if identity not in known:
                                continue
                            if HB:HB.pause(identity,bool(value.get("disable")))
                            if value.get("disable"):
                                REJOIN.pop(identity, None)
                                profiles.setdefault(str(identity), {})["enabled"] = False
                            else:
                                REJOIN[identity] = {"place": place, "delay": delay,
                                    "max_attempts": maximum, "attempts": 0, "next": 0}
                                profiles.setdefault(str(identity), {}).update({"place": place, "delay": delay,
                                    "max_attempts": maximum, "attempts": 0, "enabled": True})
                    accounts.write(PROFILES, profiles)
                return self.reply(200, {"ok": True})
            if self.path == "/check":
                info, newer = update.manifest(value.get("repo", ""))
                installable = bool(getattr(sys, "frozen", False))
                return self.reply(200, {"installed": update.VERSION, "available": info["version"], "newer": newer,
                                        "sameVersion": info["version"] == update.VERSION, "installable": installable,
                                        "repairable": installable})
            if self.path == "/install":
                if BUSY:
                    raise ValueError("Aguarde a fila de abertura terminar.")
                update.install(value.get("repo", ""), repair=value.get("repair") is True, rollback=value.get("rollback") is True)
                self.reply(200, {"ok": True})
                def close_for_update():
                    if APP_EXIT:
                        APP_EXIT()
                    else:self.server.shutdown()
                threading.Timer(.8, close_for_update).start()
                return
            if self.path == "/discord/config":
                if DISCORD_CONTROL is None:
                    raise ValueError("A integração Discord não está disponível.")
                return self.reply(200, DISCORD_CONTROL.configure(value))
            if self.path == "/discord/status":
                if DISCORD_CONTROL is None:
                    raise ValueError("A integração Discord não está disponível.")
                return self.reply(200, DISCORD_CONTROL.status())
            if self.path == "/exit":
                self.reply(200, {"ok": True})
                threading.Timer(.2, APP_EXIT or self.server.shutdown).start()
                return
            self.reply(404, {"error": "Rota indisponível."})
        except (ValueError, TypeError, AttributeError, OSError):
            error = sys.exc_info()[1]
            self.reply(400, {"error": str(error) if type(error) is ValueError else "Operação indisponível. Confira a configuração e a conexão."})

def watch_once():
    with LOCK:
        connection=getattr(FEATURES,'connection',None)
        if connection:connection.update(REJOIN,time.monotonic())
        offline=bool(FEATURES and FEATURES.poll(REJOIN))
        modern=bool(HB and HB.c['new'])
        if HB:HB.tick(offline)
        if modern and HB.service and not HB.service.running:return
        if offline:return
        if BUSY:
            return
        now = time.monotonic()
        for identity, policy in REJOIN.items():
            if connection and connection.paused(identity):continue
            beat = LIVE.get(identity)
            fault = bool(beat and beat.get("errorCode") in RECOVERY_ERROR_CODES and now - beat["received"] < 20)
            if modern:
                signal=HB.signals.get(identity)
                if not signal or signal.state!=LOST or signal.good or now<max(policy["next"],HB.safe):continue
                if identity in HB.invalid or signal.conflict:continue
                if beat and now-beat['received']<retry_interval(policy):continue
                binding=BINDINGS.get(identity)
                alive=windows.same_process(*binding) if binding else None
                waiting=signal.confirm_at is None
                if not signal.allowed(now,HB.c,alive):
                    if waiting and signal.confirm_at is not None:HB.event(identity,'Confirmação · aguardando segunda janela')
                    continue
                if alive:
                    if signal.confirm_at!=float('inf'):
                        HB.event(identity,'Processo ativo · nova abertura bloqueada')
                        signal.confirm_at=float('inf')
                    STATUS[identity]='Sem sinal · instância ainda aberta; confira o coletor'
                    continue
                fault=False
            decision=FEATURES.decision(identity,policy,beat,BINDINGS.get(identity),now) if FEATURES else None
            pending_route=connection.retry_target(identity,policy) if connection else None
            if decision is False:continue
            if not modern and decision is None:
                if not beat and not pending_route:continue
                if beat and not fault and now-beat['received']<retry_interval(policy):continue
                if now<policy['next']:continue
            if pending_route and not beat and now<policy['next']:
                continue
            if policy["attempts"] >= policy["max_attempts"]:
                STATUS[identity] = "Limite de tentativas atingido · reative para tentar novamente"
                continue
            binding = BINDINGS.get(identity)
            if not fault and binding and windows.same_process(*binding):
                STATUS[identity] = "Sem sinal · instância ainda aberta; confira o coletor"
                continue
            if modern:
                HB.event(identity,'Confirmação concluída · queda confirmada' if binding else 'Sinal ausente após segunda janela')
            policy["attempts"] += 1
            policy["next"] = now + min(3600, retry_interval(policy) * 2 ** min(policy["attempts"] - 1, 10))
            save_profiles()
            try:
                record(str(identity), f"Reconexão {policy['attempts']}/{policy['max_attempts']}")
                if fault:
                    record(str(identity), "Recuperando erro " + str(beat["errorCode"]))
                payload = {"ids": [identity], "place": policy["place"]}
                if modern:payload['_heartbeatGuard']=signal.total
                if fault:
                    payload["recover"] = True
                start_job(payload, remember_place=False)
            except (ValueError, OSError) as error:
                if modern:
                    policy['attempts']-=1
                    save_profiles()
                STATUS[identity] = str(error)
                record(str(identity), str(error))
            break


def watch():
    while not MONITOR_STOP.wait(1 if HB and HB.c['new'] else 2):
        try:
            watch_once()
        except (ValueError, OSError) as error:
            record("Monitor", str(error))

def main():
    global MULTI_HANDLE, MULTI, APP_EXIT, APP_VISIBILITY, DISCORD_CONTROL, FEATURES, PORT, HB
    import tkinter as tk
    from tkinter import messagebox
    from desktop import Desktop
    import tray

    import theme
    theme.enable_dpi()
    root = tk.Tk()
    def update_visibility(_event=None):
        global APP_VISIBILITY
        try:
            current = root.state()
        except tk.TclError:
            return
        if current == "iconic":
            APP_VISIBILITY = "Minimizado na barra de tarefas; monitoramento ativo"
        elif current == "withdrawn":
            APP_VISIBILITY = "Executando em segundo plano na bandeja"
        else:
            APP_VISIBILITY = "Janela nativa visível; monitoramento ativo"
    root.bind("<Map>", update_visibility, add="+")
    root.bind("<Unmap>", update_visibility, add="+")
    root.withdraw()
    try:
        instance=heartbeat_service.guard(accounts.ROOT)
    except OSError:
        messagebox.showerror('SK Rejoin','Outra instância já está aberta ou a pasta local está bloqueada. Confira a bandeja.',parent=root)
        root.destroy()
        return
    HB=heartbeat_monitor.Monitor(sys.modules[__name__])
    preferred=HB.c['port'] if PORT else 0
    try:
        server=heartbeat_service.bind(preferred,Handler)
        PORT=server.server_port
        HB.service=heartbeat_service.Supervisor(server,HB)
        if preferred and preferred!=PORT:HB.event(None,f'Porta ocupada · serviço na porta {PORT}')
    except OSError:
        messagebox.showerror('SK Rejoin',f'Portas {preferred} a {min(65535,preferred+10)} indisponíveis. Feche o programa que as ocupa ou verifique as permissões locais.',parent=root)
        instance.close()
        HB.close()
        root.destroy()
        return
    with server:
        from features.engine import Engine
        from features.hub import Hub
        from features import panel,mini,dialogs
        import ui_preferences
        root.withdraw()
        import queue
        started=time.monotonic()
        startup_result=queue.Queue()
        def prepare():
            try:startup_result.put((Engine(accounts.ROOT,sys.modules[__name__]),ui_preferences.load()))
            except Exception:startup_result.put((None,{}))
        threading.Thread(target=prepare,daemon=True).start()
        prepared=tk.BooleanVar(root)
        def poll_startup():
            if startup_result.empty():root.after(10,poll_startup)
            else:prepared.set(True)
        poll_startup()
        if not prepared.get():root.wait_variable(prepared)
        FEATURES,visual=startup_result.get()
        if FEATURES is None:
            messagebox.showerror('SK Rejoin','Não foi possível carregar as proteções locais. Verifique os arquivos de configuração e o disco.',parent=root)
            root.destroy()
            return
        splash=None
        def progress():
            nonlocal splash
            if FEATURES and FEATURES.on('panel') and not splash and time.monotonic()-started>=.4:
                splash=panel.splash(root,theme.PALETTES.get(visual.get('theme'),theme.VIOLET),update.VERSION,visual.get('effectsEnabled',True))
                root.update_idletasks()
        root.sk_progress=progress
        MULTI_HANDLE, MULTI = accounts.reserve_multi_instance()
        Thread = threading.Thread
        HB.service.start()
        if not FEATURES or not FEATURES.pending:restore_profiles()
        MONITOR_STOP.clear()
        watcher=Thread(target=watch, daemon=True)
        watcher.start()
        settings = accounts.read(SETTINGS, {})
        if settings.get("startWithWindows"):
            try:
                startup.set_enabled(True)
            except (ValueError, OSError) as error:
                record("Inicialização", str(error))
        import ui_text
        ui_text.configure(FEATURES.personal.get("language"))
        desktop = Desktop(root, PORT, ADMIN, ASSETS, settings)
        desktop.hb=HB
        if FEATURES:
            desktop.features=Hub(desktop,FEATURES)
            from features.global_fps_ui import Section
            desktop.global_fps=Section(desktop,GLOBAL_FPS)
            root.sk_hub=desktop.features
            if desktop.features.hidden_data:desktop.place.config(show='•')
            discord_control.features_engine=FEATURES
            if desktop.features.require_pin():desktop.features.lock()
        from ui_nova import Dashboard
        desktop.dashboard=Dashboard(desktop)
        if splash:splash.destroy()
        root.deiconify()
        APP_EXIT = lambda: desktop.events.put((lambda value, error: root.destroy(), None, None))
        accounts.write(accounts.ROOT / "tracker-bridge.json", {"port": PORT, "key": TRACKER_KEY})
        root.after(1500, update.confirm_startup)
        if not FEATURES or not FEATURES.pending:
            root.after(1500, lambda: threading.Thread(target=startup_sequence, daemon=True).start())
        try:
            desktop.add_tray(tray.attach(root, ASSETS, callbacks={
                "mini":lambda:mini.show(desktop.features) if FEATURES else None,
                "pause":lambda:desktop.run("/rejoin",{"ids":[]}),
                "reconnect":desktop.reconnect_all,
                "config":desktop.show_config,"updates":desktop.updates},
                state=lambda:desktop.state,preferences=lambda:dict(desktop.ui_prefs,mini=bool(FEATURES and FEATURES.on("mini")),central=bool(FEATURES and FEATURES.on("notifications")))))
        except ImportError:
            desktop.notice.config(text="Instale as dependências para habilitar a bandeja.")
        def finish_discord_add_request():
            if getattr(desktop, "discord_request_active", False):
                DISCORD_CONTROL.finish_add_account_request()
                desktop.discord_request_active = False
                desktop.discord_requested_username = None
        desktop.on_temporary_dialog_closed = finish_discord_add_request

        def receive_discord_add_request(username):
            def show_request(_value, _error):
                if desktop.features.locked:
                    DISCORD_CONTROL.finish_add_account_request()
                    return
                desktop.discord_requested_username = username
                desktop.discord_request_active = True
                confirmed = dialogs.notify(desktop,'askyesno',
                    "Solicitação do Discord",
                    f"Adicionar a conta Roblox {username}?\n\nO login será feito somente na janela local do Roblox.",
                    parent=root,
                )
                if confirmed and not desktop.pending:
                    desktop.manual_dialog()
                else:
                    finish_discord_add_request()
                    if confirmed:
                        desktop.notice.config(text="Já existe uma operação em andamento.")
            desktop.events.put((show_request, None, None))
        DISCORD_CONTROL = discord_control.DiscordController(
            PORT, ADMIN, lambda: public_state(include_notices=False), receive_discord_add_request)
        DISCORD_CONTROL.start_saved()
        try:
            root.mainloop()
        finally:
            STARTUP_CANCEL.set()
            MONITOR_STOP.set()
            watcher.join(2)
            if DISCORD_CONTROL is not None:
                DISCORD_CONTROL.stop()
            HB.service.close()
            HB.close()
            instance.close()
            if FEATURES:FEATURES.close()

if __name__ == "__main__":
    main()



