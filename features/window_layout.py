"""Arrange only verified top-level windows of application-bound processes."""
import ctypes as c
from ctypes import wintypes as w
from contextlib import contextmanager
from math import ceil, sqrt

MODES = ('Grade automática', 'Cascata', 'Lado a lado')
MINIMIZE, RESTORE = 'Minimizar todas', 'Restaurar todas'


def positions(rect, sizes, mode, margin, dpi):
    if not sizes:
        return []
    x, y, right, bottom = rect
    width, height = right-x, bottom-y
    n = len(sizes)
    scale = dpi/96
    cols = n if mode == MODES[2] else ceil(sqrt(n))
    rows = ceil(n/cols)
    gap = min(round(margin*scale), width//(2*cols), height//(2*rows))
    result = []
    for i, (pw, ph) in enumerate(sizes):
        if mode == MODES[1]:
            step = min(round((24+margin)*scale), min(width,height)//(2*n))
            left, top = x+i*step, y+i*step
            cw, ch = width-(n-1)*step, height-(n-1)*step
        else:
            cw = (width-(cols-1)*gap)//cols
            ch = (height-(rows-1)*gap)//rows
            left, top = x+(i%cols)*(cw+gap), y+(i//cols)*(ch+gap)
        result.append((left, top, max(1,min(cw,round(pw*scale))),
                       max(1,min(ch,round(ph*scale)))))
    return result


@contextmanager
def screen():
    user = c.WinDLL('user32',use_last_error=True)
    change = getattr(user,'SetThreadDpiAwarenessContext',None)
    old = None
    if change:
        change.argtypes, change.restype = [w.HANDLE], w.HANDLE
        old = change(-4)
    try:
        yield user
    finally:
        if old: change(old)


class Info(c.Structure):
    _fields_ = [('size',w.DWORD),('full',w.RECT),('work',w.RECT),
                ('flags',w.DWORD),('device',w.WCHAR*32)]


def displays(user):
    result = {}
    callback = c.WINFUNCTYPE(w.BOOL,w.HANDLE,w.HDC,c.POINTER(w.RECT),w.LPARAM)
    user.GetMonitorInfoW.argtypes = [w.HANDLE,c.POINTER(Info)]
    @callback
    def visit(handle, *_):
        info = Info()
        info.size = c.sizeof(info)
        if user.GetMonitorInfoW(handle,c.byref(info)):
            a,b = w.UINT(96),w.UINT(96)
            try:
                fn = c.windll.shcore.GetDpiForMonitor
                fn.argtypes = [w.HANDLE,c.c_int,c.POINTER(w.UINT),c.POINTER(w.UINT)]
                fn(handle,0,c.byref(a),c.byref(b))
            except (AttributeError,OSError):
                pass
            def bounds(r):return (r.left,r.top,r.right,r.bottom)
            result[info.device] = (bounds(info.full),bounds(info.work),a.value or 96,bool(info.flags&1))
        return True
    user.EnumDisplayMonitors(None,None,visit,0)
    return result


def monitors():
    with screen() as user:
        return displays(user)


def arrange(app, config, mode, override):
    with app.LOCK:
        bindings = dict(app.BINDINGS)
    if not bindings:return 0
    profiles = app.accounts.read(app.PROFILES,{})
    settings = app.accounts.read(app.SETTINGS,{})
    running = app.windows.running()
    def verified(uid):
        pid,stamp = bindings[uid]
        try:
            return pid in running and app.BINDINGS.get(uid)==bindings[uid] and app.windows.process_stamp(pid)==stamp
        except (OSError,ValueError):
            return False
    by_pid = {pid:uid for uid,(pid,_) in bindings.items() if verified(uid)}
    with screen() as user:
        screens = displays(user)
        dest = config['screen']
        if not dest:dest = next(k for k,v in screens.items() if v[3])
        if dest not in screens:raise ValueError('Monitor indisponível')
        full, work, dpi, _ = screens[dest]
        user.GetWindowThreadProcessId.argtypes = [w.HWND,c.POINTER(w.DWORD)]
        user.GetWindow.argtypes,user.GetWindow.restype = [w.HWND,w.UINT],w.HWND
        user.IsWindowVisible.argtypes = user.IsIconic.argtypes = user.IsZoomed.argtypes = [w.HWND]
        user.ShowWindowAsync.argtypes = [w.HWND,c.c_int]
        user.SetWindowPos.argtypes = [w.HWND,w.HWND,c.c_int,c.c_int,c.c_int,c.c_int,w.UINT]
        def owner(hwnd):
            pid = w.DWORD()
            user.GetWindowThreadProcessId(hwnd,c.byref(pid))
            return by_pid.get(pid.value)
        found = {}
        @c.WINFUNCTYPE(w.BOOL,w.HWND,w.LPARAM)
        def visit(hwnd,_):
            uid = owner(hwnd)
            if uid is not None and user.IsWindowVisible(hwnd) and not user.GetWindow(hwnd,4):
                found[uid] = hwnd if uid not in found else None
            return True
        user.EnumWindows(visit,0)
        keys = [uid for uid in bindings if found.get(uid)]
        sizes = []
        for uid in keys:
            profile = override or profiles.get(str(uid),{})
            sizes.append(tuple(profile.get(k,settings.get(k,v)) for k,v in [('width',320),('height',240)]))
        rects = positions(work if config['taskbar'] else full,sizes,mode,config['margin'],dpi)
        count = 0
        for uid,rect in zip(keys,rects):
            hwnd = found[uid]
            if not verified(uid) or owner(hwnd)!=uid:continue
            if mode in (MINIMIZE,RESTORE):
                count += bool(user.ShowWindowAsync(hwnd,6 if mode==MINIMIZE else 9))
            else:
                if user.IsIconic(hwnd) or user.IsZoomed(hwnd):user.ShowWindowAsync(hwnd,9)
                count += bool(user.SetWindowPos(hwnd,None,*rect,0x4014))
        return count
