"""Design tokens and ttk styling. No third-party theme or business rules."""
import os

SPACING = (4, 8, 12, 16)
RADII = {'small': 4, 'panel': 8}  # ttk native rectangles stay square for dense tables.
FONT = 'Segoe UI'
FONT_SIZES = {'caption': 8, 'body': 9, 'heading': 12, 'title': 16}
ROW_HEIGHT = 20
CLASSIC = dict(bg='#242424', surface='#2d2d2d', border='#505050', text='#eeeeee',
               muted='#bcbcbc', accent='#82b5f2', success='#b4dbb6', warning='#e9ce8d',
               error='#ffa0a0', info='#82b5f2', field='#202020', button='#383838',
               primary='#47698f', selection='#3b587b', alternate='#292929', hover='#464646',
               elevated='#303030', secondary='#739fce', primary_text='#ffffff', row_height=24)


def _visual_palette(accent, tint, light=False, monochrome=False):
    if light:
        return dict(bg='#F4F4F8', surface='#FFFFFF', border='#DADCE5', text='#171923',
                    muted='#656A7B', accent=accent, success='#08734F', warning='#805000',
                    error='#B4233B', info=accent, field='#F0F1F6', button='#E9EAF1',
                    primary=accent, selection='#EAE4FF', alternate='#F6F6FA',
                    hover='#E1E2EB', elevated='#FFFFFF', secondary=accent,
                    primary_text='#FFFFFF', row_height=34)
    if monochrome:
        return dict(bg='#080808', surface='#141414', border='#343434', text='#F4F4F4',
                    muted='#B7B7B7', accent=accent, success='#65D6A6', warning='#E6BD70',
                    error='#FF788E', info=accent, field='#101010', button='#242424',
                    primary=accent, selection='#303030', alternate='#191919',
                    hover='#343434', elevated='#202020', secondary=accent,
                    primary_text='#111111' if accent == '#FFFFFF' else '#FFFFFF', row_height=34)
    return dict(bg='#0B0B12', surface='#191824', border='#343142', text='#F3F4FF',
                muted='#A1A6BE', accent=tint, success='#49E1B1', warning='#FFBF68',
                error='#FF788E', info=tint, field='#101320', button='#222637',
                primary=accent, selection='#2B2048', alternate='#191D2B',
                hover='#34394F', elevated='#202438', secondary=tint,
                primary_text='#000000', row_height=34)


VIOLET = _visual_palette('#8B5CF6', '#A78BFA')
BLUE = _visual_palette('#3B82F6', '#83BFFF')
MINT = _visual_palette('#34D399', '#5FEEC3')
PINK = _visual_palette('#EC4899', '#FF97C7')
BLACK = _visual_palette('#FFFFFF', '#DDDDDD', monochrome=True)
WHITE = _visual_palette('#000000', '#333333', light=True)
DARK_PREMIUM = VIOLET
MIDNIGHT_AURORA = MINT
DARK = DARK_PREMIUM
LIGHT = CLASSIC
PALETTES = {
    'red': _visual_palette('#EF4444','#FF9999'), 'orange': _visual_palette('#F97316','#FFB780'),
    'violet': VIOLET, 'blue': BLUE, 'mint': MINT, 'pink': PINK,
    'black': BLACK, 'white': WHITE, 'custom': VIOLET,
    'classic': CLASSIC, 'dark_premium': VIOLET, 'midnight_aurora': MINT,
    'dark': VIOLET, 'light': CLASSIC, 'system': VIOLET,
}
# Original colors are aliases so existing dialogs can migrate incrementally.
ALIASES = {'#242424':'bg', '#2d2d2d':'surface', '#505050':'border', '#eeeeee':'text',
           '#bcbcbc':'muted', '#82b5f2':'accent', '#383838':'button', '#3b587b':'selection',
           '#303030':'button', '#464646':'hover', '#202020':'field', '#454545':'button',
           '#414141':'button', '#555555':'hover', '#292929':'alternate', '#b4dbb6':'success',
           '#bbbbbb':'muted', '#ffa0a0':'error', '#e9ce8d':'warning', '#47698f':'primary',
           '#739fce':'hover', '#ffffff':'text', '#0e101a':'bg', '#171a27':'surface',
           '#2a2f42':'border', '#f3f4ff':'text', '#a1a6be':'muted', '#845aff':'accent',
           '#222637':'button', '#101320':'field', '#211e38':'selection'}


def windows_theme():
    if os.name != 'nt': return 'dark'
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r'Software\Microsoft\Windows\CurrentVersion\Themes\Personalize') as key:
            return 'light' if winreg.QueryValueEx(key, 'AppsUseLightTheme')[0] else 'dark'
    except OSError: return 'dark'


def enable_dpi():
    if os.name == 'nt':
        import ctypes
        try: ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
        except (AttributeError, OSError): pass


def application_palette(mode, custom, light=False):
    """Resolve all window, card and control colors together."""
    import re
    from sk_settings.themes import blend, contrast
    base = PALETTES.get(mode, VIOLET)
    if mode in ('black', 'white', 'classic'):
        return dict(base)
    accent = custom if mode == 'custom' and re.fullmatch('#[0-9a-fA-F]{6}', custom) else base['primary']
    p = dict(WHITE if light else base)
    neutral = '#FFFFFF' if light else '#080808'
    levels = dict(bg=.055, surface=.012, alternate=.045, field=.065,
                  button=.105, elevated=.027, hover=.16, border=.23, selection=.18)
    if not light:
        levels = dict(bg=.04, surface=.085, alternate=.105, field=.055,
                      button=.15, elevated=.12, hover=.21, border=.27, selection=.24)
    for role, strength in levels.items():
        # Neutral underlay keeps very dark or very light HEX choices usable.
        underlay = neutral if light else blend(neutral, '#777777', strength*.68)
        p[role] = blend(underlay, accent, strength)
    detail = accent
    for step in range(1, 11):
        if min(contrast(detail, p[k]) for k in ('surface','selection','button','field')) >= 4.5:
            break
        detail = blend(accent, p['text'], step/10)
    p.update(primary=accent, primary_text=readable_ink(accent), accent=detail,
             secondary=detail, info=detail)
    return p


def resolve(color, palette):
    key = ALIASES.get(str(color).lower())
    if key: return palette[key]
    for source in PALETTES.values():
        for name, value in source.items():
            if str(color).lower() == str(value).lower(): return palette[name]
    return color


def apply(root, palette, scale=1.0, effects_enabled=True, animation_intensity='suave', compact_layout=False):
    from tkinter import ttk
    # Native themed controls keep keyboard/focus behavior and do not grow the EXE.
    style = ttk.Style(root)
    style.layout('Treeview',[('Treeview.treearea',{'sticky':'nswe'})])
    row_height = palette.get('row_height', ROW_HEIGHT)
    if compact_layout:
        row_height = min(row_height, 38)
    style.configure('Treeview', background=palette['surface'], fieldbackground=palette['surface'],
                    foreground=palette['text'], rowheight=round(row_height*scale), indent=0, borderwidth=0,
                    bordercolor=palette['border'], lightcolor=palette['border'], darkcolor=palette['border'], relief='flat', font=(FONT, 9))
    style.configure('Treeview.Heading', background=palette['button'], foreground=palette['text'],
                    relief='flat', padding=(6, 4), font=(FONT, 9, 'bold'))
    style.map('Treeview', background=[('selected',palette['selection'])], foreground=[])
    style.configure('TNotebook', background=palette['bg'], borderwidth=0)
    # The single-page workspace has no decorative notebook frame.
    style.configure('Workspace.TNotebook',background=palette['bg'],borderwidth=0,
                    bordercolor=palette['bg'],lightcolor=palette['bg'],darkcolor=palette['bg'])
    style.configure('Settings.TNotebook',background=palette['bg'],borderwidth=0,
                    bordercolor=palette['bg'],lightcolor=palette['bg'],darkcolor=palette['bg'])
    style.configure('TNotebook.Tab', background=palette['button'], foreground=palette['text'], padding=(12, 6))
    style.map('TNotebook.Tab', background=[('selected',palette['selection'])], foreground=[('selected',palette['text'])])
    style.configure('TCombobox', fieldbackground=palette['field'], background=palette['button'],
                    foreground=palette['text'], arrowcolor=palette['text'])
    style.map('TCombobox', fieldbackground=[('readonly',palette['field'])], foreground=[('readonly',palette['text'])])
    style.configure('TProgressbar', background=palette['accent'], troughcolor=palette['field'])
    for direction in ('Vertical','Horizontal'):
        style.configure(direction+'.TScrollbar', background=palette['button'], troughcolor=palette['bg'], borderwidth=0)
    previous = getattr(root, '_last_sk_palette', {})
    root._last_sk_palette = dict(palette)
    previous_roles = {str(value).lower():role for role,value in previous.items()
                      if role in ('bg','surface','alternate','field','button','elevated','hover','border','selection')}
    def walk(widget):
        for option in ('background','foreground','activebackground','activeforeground',
                       'insertbackground','highlightbackground','highlightcolor','selectcolor','selectbackground','selectforeground'):
            try:
                current = widget.cget(option)
                role = previous_roles.get(str(current).lower())
                if role and option in ('background','activebackground','highlightbackground','selectbackground'):
                    mapped = palette[role]
                else:
                    mapped = palette['text'] if option=='selectforeground' else resolve(current, palette)
                if str(current).lower() in ('systembuttonface','systemwindow','systemwindowtext','systembuttontext','white','black'):
                    mapped=palette['field'] if option=='background' and widget.winfo_class() in ('Entry','Text','Listbox') else palette['surface'] if option.endswith('background') or option in ('background','selectcolor') else palette['text']
                if mapped != current: widget.configure(**{option:mapped})
            except Exception: pass  # ttk options differ by widget; no I/O or business exceptions here.
        kind=widget.winfo_class()
        if kind in ('Entry','Checkbutton','Radiobutton','Scale'):
            widget.config(bg=palette['field' if kind=='Entry' else 'surface'],fg=palette['text'])
        if kind=='Label' and widget.cget('text')=='SK REJOIN':
            widget.config(fg=palette['accent'])
        if kind=='Scale':
            widget.config(troughcolor=palette['button'],activebackground=palette['accent'])
        if kind in ('Frame','Canvas','Label','Checkbutton','Radiobutton'):
            # Light palettes share white with foreground tokens. Resolve by role.
            bg=str(widget.cget('background')).lower()
            if bg in {palette['text'].lower(),palette['muted'].lower(),palette['accent'].lower()}:
                widget.config(bg=palette['surface'])
            if kind=='Label' and str(widget.cget('fg')).lower()==str(widget.cget('bg')).lower():
                widget.config(fg=palette['text'])
        if widget.winfo_class() == 'Button':
            style_button(widget, palette, effects_enabled, animation_intensity)
        if widget.winfo_class() == 'Menu':
            widget.configure(bg=palette['surface'],fg=palette['text'],activebackground=palette['selection'],activeforeground=palette['text'])
            try:
                end = widget.index('end')
                for index in range((end or 0)+1):
                    if widget.type(index)=='cascade': walk(widget.nametowidget(widget.entrycget(index,'menu')))
            except Exception: pass
        for child in widget.winfo_children(): walk(child)
    walk(root)
    root.configure(bg=palette['bg'])

def scale_for(root):
    """Use Windows DPI rather than Tk's default points-to-pixels rounding."""
    if os.environ.get('SK_UI_CAPTURE_SCALE') in ('1.0','1.25','1.5','2.0'):
        return float(os.environ['SK_UI_CAPTURE_SCALE'])
    if os.name=='nt':
        try:
            import ctypes
            fn=ctypes.windll.user32.GetDpiForWindow
            fn.argtypes=[ctypes.c_void_p];fn.restype=ctypes.c_uint
            dpi=fn(root.winfo_id())
            if dpi:return max(1.0,dpi/96)
        except (AttributeError,OSError):pass
    return max(1.0,round(root.winfo_fpixels('1i')/96*4)/4)

def work_area(root):
    if os.name=='nt':
        try:
            import ctypes
            from ctypes import wintypes
            class MonitorInfo(ctypes.Structure):
                _fields_=[('size',wintypes.DWORD),('monitor',wintypes.RECT),('work',wintypes.RECT),('flags',wintypes.DWORD)]
            user=ctypes.windll.user32
            user.MonitorFromWindow.argtypes=[ctypes.c_void_p,wintypes.DWORD]
            user.MonitorFromWindow.restype=ctypes.c_void_p
            info=MonitorInfo();info.size=ctypes.sizeof(info)
            user.GetMonitorInfoW.argtypes=[ctypes.c_void_p,ctypes.POINTER(MonitorInfo)]
            if user.GetMonitorInfoW(user.MonitorFromWindow(root.winfo_id(),2),ctypes.byref(info)):
                r=info.work
                return r.left,r.top,r.right-r.left,r.bottom-r.top
        except (AttributeError,OSError):pass
    return 0,0,root.winfo_screenwidth(),root.winfo_screenheight()


def style_button(widget, palette, effects_enabled=True, animation_intensity='suave'):
    role=getattr(widget,'_sk_role','primary' if getattr(widget,'_sk_primary',False) else 'secondary')
    widget._sk_role=role
    primary=role=='primary'
    bg=palette['primary'] if primary else widget.master.cget('bg') if role=='discreet' else palette['button']
    fg=palette.get('primary_text','#ffffff') if primary else palette['text']
    widget.configure(bg=bg, fg=fg, activebackground=palette['selection'] if primary else palette['hover'],
        activeforeground=fg, disabledforeground=palette['muted'], relief='flat', overrelief='flat', bd=0,
        highlightthickness=1, highlightbackground=bg, highlightcolor=palette['accent'],
        padx=8, pady=3, font=(FONT,9), takefocus=True)
    widget._sk_palette=palette
    widget._sk_background=bg
    widget._sk_effects_enabled=effects_enabled
    widget._sk_animation_intensity=animation_intensity
    if not getattr(widget,'_sk_bound',False):
        widget._sk_bound=True
        def enter(event):
            p=widget._sk_palette
            if str(widget.cget('state'))!='disabled' and widget._sk_effects_enabled and widget._sk_animation_intensity!='reduzida':widget.config(bg=p['hover'] if widget._sk_role!='primary' else p['primary'])
        def leave(event):widget.config(bg=widget._sk_background)
        widget.bind('<Enter>',enter,add='+')
        widget.bind('<Leave>',leave,add='+')
        widget.bind('<ButtonPress-1>',lambda event:widget.config(relief='sunken') if str(widget.cget('state'))!='disabled' else None,add='+')
        widget.bind('<ButtonRelease-1>',lambda event:widget.config(relief='flat'),add='+')


def readable_ink(color):
    channels=[int(color[i:i+2],16)/255 for i in (1,3,5)]
    luminance=sum(w*(v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4)
                  for w,v in zip((.2126,.7152,.0722),channels))
    return '#000000' if luminance>.179 else '#FFFFFF'
