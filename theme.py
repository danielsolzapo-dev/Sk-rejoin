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
DARK_PREMIUM = dict(bg='#090D14', surface='#111827', border='#263449', text='#E8EEF6',
                    muted='#9CA3AF', accent='#548CFF', secondary='#548CFF', success='#35D69A',
                    warning='#F4BD50', error='#F16B78', info='#548CFF', field='#0D1420',
                    button='#192334', primary='#7955FF', selection='#241A46', alternate='#111827',
                    hover='#263449', elevated='#192334', primary_text='#ffffff', row_height=46)
MIDNIGHT_AURORA = dict(bg='#101018', surface='#191927', border='#34344A', text='#F4F3FF',
                       muted='#A6A5BC', accent='#8B7CFF', secondary='#8B7CFF', success='#45D6A5',
                       warning='#FFC66D', error='#FF7185', info='#00D4C7', field='#141421',
                       button='#24243A', primary='#00D4C7', selection='#10282F', alternate='#191927',
                       hover='#30304A', elevated='#24243A', primary_text='#101018', row_height=46)

# Six accent identities adapted from the native Windows visual preview.
VIOLET = dict(bg='#0E101A', surface='#171A27', border='#2A2F42', text='#F3F4FF',
              muted='#B6BAD0', accent='#B99DFF', secondary='#B99DFF', success='#49E1B1',
              warning='#FFCF78', error='#FF8DA1', info='#B99DFF', field='#101320',
              button='#222637', primary='#845AFF', selection='#2A2347', alternate='#121521',
              hover='#34394F', elevated='#211E38', primary_text='#000000', row_height=46)
BLUE = dict(bg='#0B1422', surface='#142238', border='#29415F', text='#EFF6FF',
            muted='#B5C7DD', accent='#83BFFF', secondary='#83BFFF', success='#6BE0B5',
            warning='#FFD080', error='#FF9AA7', info='#83BFFF', field='#0D1B2D',
            button='#203653', primary='#2563EB', selection='#1B3150', alternate='#112038',
            hover='#2B4668', elevated='#1C304B', primary_text='#FFFFFF', row_height=46)
MINT = dict(bg='#0C1717', surface='#142522', border='#29463E', text='#F0FFF9',
            muted='#B3D4C8', accent='#5FEEC3', secondary='#5FEEC3', success='#5FEEC3',
            warning='#FFD17A', error='#FF9AA7', info='#7EE8D0', field='#0E201C',
            button='#203A32', primary='#0F765F', selection='#1A3B31', alternate='#11201D',
            hover='#315348', elevated='#1B302A', primary_text='#FFFFFF', row_height=46)
ROSE = dict(bg='#1B1018', surface='#291725', border='#513047', text='#FFF2F8',
            muted='#D7B8CA', accent='#FF97C7', secondary='#FF97C7', success='#70DDB6',
            warning='#FFD080', error='#FF9AA7', info='#FF97C7', field='#21121D',
            button='#3A2334', primary='#B92C70', selection='#48243A', alternate='#241520',
            hover='#56364C', elevated='#342033', primary_text='#FFFFFF', row_height=46)
MONO_DARK = dict(bg='#000000', surface='#101010', border='#343434', text='#FFFFFF',
                 muted='#D0D0D0', accent='#FFFFFF', secondary='#FFFFFF', success='#D5D5D5',
                 warning='#FFFFFF', error='#EEEEEE', info='#FFFFFF', field='#080808',
                 button='#222222', primary='#F0F0F0', selection='#333333', alternate='#141414',
                 hover='#444444', elevated='#242424', primary_text='#000000', row_height=46)
MONO_LIGHT = dict(bg='#F4F4F4', surface='#FFFFFF', border='#DADADA', text='#111111',
                  muted='#555555', accent='#111111', secondary='#111111', success='#245B43',
                  warning='#805500', error='#A32222', info='#111111', field='#F7F7F7',
                  button='#EAEAEA', primary='#222222', selection='#E0E0E0', alternate='#F3F3F3',
                  hover='#DDDDDD', elevated='#FFFFFF', primary_text='#FFFFFF', row_height=46)

# Compatibility aliases for existing call sites and saved preferences.
DARK = DARK_PREMIUM
LIGHT = CLASSIC
PALETTES = {'classic': CLASSIC, 'dark_premium': DARK_PREMIUM, 'midnight_aurora': MIDNIGHT_AURORA,
            'violet': VIOLET, 'blue': BLUE, 'mint': MINT, 'rose': ROSE,
            'mono_dark': MONO_DARK, 'mono_light': MONO_LIGHT,
            'dark': DARK_PREMIUM, 'light': CLASSIC, 'system': DARK_PREMIUM}
# Original colors are aliases so existing dialogs can migrate incrementally.
ALIASES = {'#242424':'bg', '#2d2d2d':'surface', '#505050':'border', '#eeeeee':'text',
           '#bcbcbc':'muted', '#82b5f2':'accent', '#383838':'button', '#3b587b':'selection',
           '#303030':'button', '#464646':'hover', '#202020':'field', '#454545':'button',
           '#414141':'button', '#555555':'hover', '#292929':'alternate', '#b4dbb6':'success',
           '#bbbbbb':'muted', '#ffa0a0':'error', '#e9ce8d':'warning', '#47698f':'primary',
           '#739fce':'hover', '#ffffff':'surface'}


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


def resolve(color, palette):
    key = ALIASES.get(str(color).lower())
    if key: return palette[key]
    for source in (CLASSIC, DARK_PREMIUM, MIDNIGHT_AURORA):
        for name, value in source.items():
            if str(color).lower() == value: return palette[name]
    return color



def with_accent(palette, color):
    """Return a palette copy with a user-selected accent, without mutating presets."""
    import re
    if not isinstance(color, str) or not re.fullmatch(r'#[0-9a-fA-F]{6}', color):
        return dict(palette)
    result = dict(palette)
    color = color.upper()
    result.update(primary=color)
    rgb = [int(color[i:i+2], 16) / 255 for i in (1, 3, 5)]
    linear = [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in rgb]
    luminance = .2126 * linear[0] + .7152 * linear[1] + .0722 * linear[2]
    result['primary_text'] = '#000000' if luminance > .179 else '#FFFFFF'
    # Accent is also used as a text token; keep it readable on both app surfaces.
    foreground = '#000000' if luminance > .179 else '#FFFFFF'
    result.update(accent=foreground, secondary=foreground, info=foreground)
    return result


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
    def walk(widget):
        for option in ('background','foreground','activebackground','activeforeground',
                       'insertbackground','highlightbackground','highlightcolor','selectcolor','selectbackground','selectforeground'):
            try:
                current = widget.cget(option)
                mapped = palette['text'] if option=='selectforeground' else resolve(current, palette)
                if str(current).lower() in ('systembuttonface','systemwindow','systemwindowtext','systembuttontext','white','black'):
                    mapped=palette['field'] if option=='background' and widget.winfo_class() in ('Entry','Text','Listbox') else palette['surface'] if option.endswith('background') or option in ('background','selectcolor') else palette['text']
                if mapped != current: widget.configure(**{option:mapped})
            except Exception: pass  # ttk options differ by widget; no I/O or business exceptions here.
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
