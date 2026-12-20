"""Presentation-only extensions. Workers do I/O; Tk callbacks only render and dispatch."""
from ui_text import tr,display
from features.dialogs import notify as show_message
import json
import re
import time
from threading import Thread
import tkinter as tk
from tkinter import ttk, messagebox
import theme
import ui_preferences
from ui_refinement import RefinedUI, semantic_state
from ui_controls import RoundedButton

class WorkspaceUI(RefinedUI):

    def init_workspace(self):
        self.palette = dict(theme.DARK_PREMIUM)
        self.ui_prefs = dict(ui_preferences.DEFAULTS)
        self.ui_scale = theme.scale_for(self.root)
        self.sort_column = 'account'
        self.sort_reverse = False
        self.row_cache = {}
        self.drag_start = None
        self.removal_timer = None
        self.ui_config_dirty = False
        self.profile_dirty = False
        self.current_profile_id = None
        if not hasattr(self, 'theme_choice'):
            self.theme_choice = tk.StringVar(value='dark_premium')
        self.profile_window.protocol('WM_DELETE_WINDOW', self.close_profile)
        self.profile_window.bind('<KeyRelease>', lambda event: setattr(self, 'profile_dirty', True), add='+')
        self.root.configure(menu=self.menubar)
        self.initial_size_calibrated = False

        def mapped(event):
            if event.widget is self.root and (not self.initial_size_calibrated):
                self.initial_size_calibrated = True
                self.root.after_idle(self.calibrate_content_size)
        self.root.bind('<Map>', mapped, add='+')
        for index in range(4):
            self.menubar.entryconfigure(index, underline=1 if index == 3 else 0)
        for parent in (0, 1):
            menu = self.root.nametowidget(self.menubar.entrycget(parent, 'menu'))
            for index in range((menu.index('end') or 0) + 1):
                if menu.type(index) != 'command':
                    continue
                label = menu.entrycget(index, 'label')
                shortcut = 'Ctrl+N' if label.startswith(tr('ui_fadcf2d5a3d5')) else 'Ctrl+A' if label == tr('ui_8366d72b4661') else tr('ui_717e1e93af99') if label.startswith(tr('ui_4bd4ea834263')) else ''
                if shortcut:
                    menu.entryconfigure(index, accelerator=shortcut)
        view = self.root.nametowidget(self.menubar.entrycget(2, 'menu'))
        for label, mode in [('Violeta', 'violet'), ('Azul', 'blue'), ('Menta', 'mint'),
                            ('Rosa', 'pink'), ('Preto', 'black'), ('Branco', 'white')]:
            view.add_radiobutton(label=label, variable=self.theme_choice, value=mode,
                                 command=lambda m=mode: self.choose_theme(m))
        view.add_command(label=tr('ui_b489c2383f34'), command=self.column_dialog)
        view.add_command(label=tr('ui_318f59b9332a'), command=self.first_run)
        self.table.bind('<Control-a>', lambda e: (self.select_all(), 'break')[-1])
        self.table.bind('<ButtonPress-1>', self.begin_drag, add='+')
        self.table.bind('<B1-Motion>', self.drag_select, add='+')
        self.table.bind('<ButtonRelease-1>', lambda e: self.persist_columns(), add='+')
        for col in self.table['columns']:
            self.table.heading(col, command=lambda c=col: self.sort_by(c))
        for key, action in [('<Control-n>', self.manual_dialog), ('<Control-f>', self.show_search), ('<Control-Return>', self.launch), ('<Control-r>', lambda: self.action('/reconnect')), ('<Control-comma>', self.show_config), ('<Control-k>', self.command_palette), ('<F5>', self.refresh)]:
            self.root.bind(key, lambda event, a=action: 'break' if getattr(getattr(self,'features',None),'locked',False) else (a(), 'break')[-1])
        self.table.bind('<Delete>', lambda event: self.remove())
        self.banner = tk.Frame(self.main_area)
        self.banner_text = tk.Label(self.banner, anchor='w', justify='left')
        self.banner_text.pack(side='left', fill='x', expand=True, padx=8, pady=4)
        self.banner_action = self.rounded_button(self.banner, tr('ui_95d2c5ee416c'), self.undo_remove)
        self.banner_action.pack(side='right', padx=4)
        self.empty = tk.Frame(self.table)
        tk.Label(self.empty, text='＋', font=(theme.FONT, 22)).pack()
        tk.Label(self.empty, text=tr('ui_3f30d45a34e1'), font=(theme.FONT, 11, 'bold')).pack(pady=4)
        self.button(self.empty, tr('ui_b96eb457a37b'), self.manual_dialog, True).pack(pady=4)
        self.destination_error = tk.Label(self.place.master, text='', anchor='w', font=(theme.FONT, 8))
        self.destination_error.grid(row=5, column=0, sticky='new', pady=3)
        self.place.bind('<KeyRelease>', lambda event: self.validate_destination())
        self.place.bind('<<Paste>>', lambda event: self.root.after_idle(self.validate_destination))
        self.table.bind('<Motion>', self.row_tooltip, add='+')
        self.table.bind('<Leave>', lambda event: self.hide_tooltip())
        self.tip = None
        self.tip_after = None
        self.place.bind('<Down>', self.destination_history)
        for button in (self.open_button, self.reconnect_button):
            self.install_tooltip(button, lambda b=button: getattr(b, '_sk_reason', '') or b.cget('text'))
        self.install_tooltip(self.place, tr('ui_c7d0f2b4503e'))
        self.statusbar = tk.Frame(self.main_area)
        self.statusbar.pack(before=self.tabs, side='bottom', fill='x', pady=(2, 0))
        self.version_chip = self.label(self.statusbar, tr('ui_4176882510c1'), size=8, color=self.palette['muted'])
        self.version_chip.pack(side='left', padx=(0, 8))
        self.button(self.statusbar, tr('ui_040835e837a6'), self.diagnostic).pack(side='left', padx=2)
        self.update_chip = self.button(self.statusbar, tr('ui_cfeb11c07f77'), self.updates)
        self.update_chip.pack(side='right')
        self.footer_selection = self.label(self.statusbar, tr('ui_2e5298fd2ee8'), size=8, color=self.palette['muted'])
        self.footer_selection.pack(side='right', padx=(0, 8))
        self.last_check = '—'
        self.icons = {}
        self.table.configure(show=tr('ui_018d185002bd'))
        self.table.column('#0', width=round(36 * self.ui_scale), stretch=False, minwidth=32)
        self.load_ui_icons()
        self.apply_theme('dark_premium')
        self.init_refinement()
        utilities=self.root.nametowidget(self.menubar.entrycget(1,'menu'))
        def load():
            value = ui_preferences.load()
            detected = theme.windows_theme()
            self.events.put((self.preferences_loaded, (value, detected), None))
        Thread(target=load, daemon=True).start()

    def preferences_loaded(self, value, error):
        prefs, system = value
        for key in ('favoritesV1','orderV1'):
            if not isinstance(prefs.get(key),list):prefs[key]=[]
            prefs[key]=[v for v in prefs[key] if isinstance(v,str) and v.isdecimal()]
        self.ui_prefs = prefs
        if hasattr(self,'dashboard'):
            self.dashboard.switch(prefs.get('dashboardV2','nova')=='nova',False)
        self.system_theme = system
        options=prefs.get('cardsV1',{})
        if not isinstance(options,dict):options={}
        for key,(widget,default) in self.visual_scales.items():
            val=options.get(key,default)
            widget.set(val if type(val)==int else default)
        if hasattr(self, 'custom_accent'):
            self.custom_accent.delete(0, 'end')
            self.custom_accent.insert(0, prefs.get('customAccent', '#8B5CF6'))
        if hasattr(self, 'effects_option'):
            self.effects_option.set(bool(prefs.get('effectsEnabled', True)))
        if hasattr(self, 'animation_choice'):
            self.animation_choice.set('Reduzida' if prefs.get('animationIntensity') == 'reduzida' else 'Suave')
        self.minimize_option.set(bool(prefs.get('minimizeToTray', True)))
        self.notify_option.set(bool(prefs.get('notifications', False)))
        stored_theme = {'dark':'dark_premium','light':'classic'}.get(prefs.get('theme'), prefs.get('theme', 'dark_premium'))
        if stored_theme == 'system': stored_theme = 'white' if system == 'light' else 'violet'
        legacy = {'dark_premium':'violet', 'midnight_aurora':'mint'}
        stored_theme = legacy.get(stored_theme, stored_theme)
        if stored_theme not in ('classic','violet','blue','mint','pink','red','orange','black','white','custom'):
            stored_theme='violet'
        self.theme_choice.set(stored_theme)
        self.apply_theme(stored_theme)
        columns = [c for c in prefs.get('columns', []) if c in self.table['columns']]
        if columns:
            self.table.configure(displaycolumns=columns)
        for col, width in prefs.get('widths', {}).items():
            if col in self.table['columns'] and type(width) is int and (45 <= width <= 1200):
                self.table.column(col, width=width)
        self.user_widths = dict(prefs.get('manualWidths', {}))
        self.render_refinement()
        self.validate_destination()
        if not prefs.get('onboarded') and (not self.rows):
            self.show_banner(tr('ui_5671c8725752'), self.first_run, tr('ui_8d04ebe0bc07'))
        self.root.after(10000, self.poll_windows_theme)

    def poll_windows_theme(self):
        if self.theme_choice.get() == 'system':

            def worker():
                value = theme.windows_theme()
                self.events.put((lambda value, error: self.apply_theme(value), value, None))
            Thread(target=worker, daemon=True).start()
        self.root.after(10000, self.poll_windows_theme)

    def persist_ui(self):
        if hasattr(self,'features'):self.features.track('Preferências visuais')
        snapshot = json.loads(json.dumps(self.ui_prefs))
        revision = time.monotonic_ns()

        def worker():
            try:
                ui_preferences.save(snapshot, revision)
            except OSError:
                self.events.put((lambda value, error: self.notice.config(text=tr('ui_af2e99d571cf')), None, None))
        Thread(target=worker, daemon=True).start()

    def choose_theme(self, mode):
        personal=getattr(getattr(self,'features',None),'personal',None)
        if personal and personal.auto.active:
            personal.save(mode='Manual')
            personal.auto.active=None
            if getattr(self,'dashboard',None):self.dashboard.schedule()
        if mode not in ('classic', 'violet', 'blue', 'mint', 'pink', 'red', 'orange', 'black', 'white', 'custom'):
            mode = 'violet'
        if mode in ('black', 'white'):
            self.ui_prefs['novaDark'] = mode == 'black'
        self.ui_prefs['theme'] = mode
        self.theme_choice.set(mode)
        self.apply_theme(mode)
        self.persist_ui()

    def apply_custom_accent(self):
        value = '#' + self.custom_accent.get().strip().removeprefix('#')
        if re.fullmatch(r'#[0-9a-fA-F]{3}', value):
            value = '#' + ''.join(c*2 for c in value[1:])
        if not re.fullmatch(r'#[0-9a-fA-F]{6}', value):
            show_message(self,'showerror','Cor personalizada', 'Informe uma cor hexadecimal válida, por exemplo #8B5CF6.', parent=self.settings_window)
            return
        self.custom_accent.delete(0, 'end')
        self.custom_accent.insert(0, value.upper())
        self.ui_prefs['customAccent'] = value.upper()
        self.choose_theme('custom')

    def apply_theme(self, mode):
        mode = {'dark':'violet','dark_premium':'violet','midnight_aurora':'mint',
                'light':'classic'}.get(mode, mode)
        if mode in ('classic','violet','blue','mint','pink','red','orange','black','white','custom') and hasattr(self, 'theme_choice'):
            self.theme_choice.set(mode)
        self.palette = dict(theme.PALETTES.get(mode, theme.VIOLET))
        if mode == 'custom':
            accent = str(self.ui_prefs.get('customAccent', '#8B5CF6'))
            if re.fullmatch(r'#[0-9a-fA-F]{6}', accent):
                from ui_deck import mix
                tint=mix(accent,'#FFFFFF',.48)
                self.palette.update(accent=tint,primary=accent,secondary=tint,
                                    primary_text=theme.readable_ink(accent),
                                    selection=mix(self.palette['surface'],accent,.23))
        theme.apply(self.root, self.palette, getattr(self, 'ui_scale', 1.0),
                    bool(self.ui_prefs.get('effectsEnabled', True)), self.ui_prefs.get('animationIntensity', 'suave'),
                    getattr(self, 'compact_layout', False))
        if hasattr(self, 'nav_bar'):
            self.nav_bar.config(bg=self.palette['surface'])
            if hasattr(self, 'sidebar_brand'):
                self.sidebar_brand.config(bg=self.palette['surface'], fg=self.palette['text'])
            if hasattr(self, 'sidebar_subtitle'):
                self.sidebar_subtitle.config(bg=self.palette['surface'], fg=self.palette['muted'])
            if hasattr(self, 'sidebar_theme_label'):
                self.sidebar_theme_label.config(bg=self.palette['surface'], fg=self.palette['muted'])
            theme_names = {'violet':'VIOLETA','blue':'AZUL','mint':'MENTA','pink':'ROSA','red':'VERMELHO','orange':'LARANJA',
                           'black':'PRETO','white':'BRANCO','custom':'PERSONALIZADO','classic':'CLÁSSICO'}
            if hasattr(self, 'sidebar_theme_label'):
                self.sidebar_theme_label.config(text='TEMA  /  '+theme_names.get(self.theme_choice.get(), 'VIOLETA'))
            for dot in getattr(self, 'theme_dots', []):
                mode = dot._sk_theme_mode
                color = theme.PALETTES[mode]['primary']
                dot.config(bg=self.palette['surface'], fg=color, activebackground=self.palette['surface'],
                           activeforeground=color, highlightthickness=1,
                           highlightbackground=self.palette['accent'] if self.theme_choice.get()==mode else self.palette['border'])
            for title, button in self.sidebar_nav.items():
                active = title == getattr(self, 'current_page', 'Contas')
                if getattr(button, '_rounded_button', False):
                    button.set_palette(self.palette, active=active)
                else:
                    button.config(bg=self.palette['primary'] if active else self.palette['surface'], fg='#ffffff' if active else self.palette['muted'], activebackground=self.palette['hover'], activeforeground=self.palette['text'])
            self.metrics_frame.config(bg=self.palette['bg'])
            for card in getattr(self, 'metric_cards', []):
                card.config(bg=self.palette['surface'], highlightbackground=self.palette['border'])
                for child in card.winfo_children(): child.config(bg=self.palette['surface'])
            for index, color_key in enumerate(('secondary','success','error')):
                if index < len(getattr(self, 'metrics', [])):
                    self.metrics[index].config(fg=self.palette[color_key])
            self.metrics_frame.pack_configure(side='top', fill='x', pady=(0, 4 if getattr(self, 'compact_layout', False) else 6))
            if not self.filters_frame.winfo_manager():
                if getattr(self, 'compact_layout', False):
                    self.filters_frame.pack(fill='x', pady=(0, 3), before=self.table.master)
                else:
                    self.filters_frame.pack(fill='x', pady=(0, 5), before=self.table.master)
        if hasattr(self, 'table'):
            for name, color in [('even', 'surface'), ('odd', 'alternate'), ('online', 'success'), ('offline', 'muted'), ('error', 'error'), ('block', 'warning')]:
                self.table.tag_configure(name, **{'background' if name in ('even', 'odd') else 'foreground': self.palette[color]})
        if getattr(self, 'icons', None):
            self.refresh_icon_rows()
        for button in getattr(self, 'settings_buttons', []):
            button.set_palette(self.palette)
        if hasattr(self, 'refresh_config_nav'):
            self.refresh_config_nav()
        if hasattr(self, 'destination_error'):
            self.destination_error.config(fg=self.palette['error'])
        self.style_refinement()
        self.refresh_appearance_cards()
        if hasattr(self,'features'):self.features.refresh_tools()
        if hasattr(self, 'deck'): self.deck.update()
        if getattr(self, 'dashboard', None):
            self.dashboard.schedule()

    def rounded_button(self, parent, text, action, primary=False, nav=False, width=None, height=None):
        buttons = getattr(self, 'settings_buttons', None)
        if buttons is None:
            self.settings_buttons = buttons = []
        button = RoundedButton(parent, display(text), action, self.palette,
                               getattr(self, 'ui_scale', 1.0), primary=primary, nav=nav, width=width, height=height)
        buttons.append(button)
        return button

    def settings_button(self, parent, text, action, primary=False, nav=False, width=None, height=None):
        return self.rounded_button(parent, text, action, primary=primary, nav=nav, width=width, height=height)

    def persist_columns(self):
        self.ui_prefs['columns'] = list(self.table['displaycolumns'])
        self.ui_prefs['widths'] = {col: self.table.column(col, 'width') for col in self.table['columns']}
        self.persist_ui()
        if getattr(self,'refined',False):self.schedule_fit()

    def column_dialog(self):
        body = self.dialog(tr('ui_1d109f1da215'))
        order = list(self.table['displaycolumns'])
        all_columns = list(self.table['columns'])
        order += [col for col in all_columns if col not in order]
        box = tk.Listbox(body, height=7, exportselection=False)
        box.pack(fill='x', pady=8)
        variables = {col: tk.BooleanVar(value=col in self.table['displaycolumns']) for col in order}
        for col in order:
            tk.Checkbutton(body, text=self.table.heading(col, 'text'), variable=variables[col]).pack(anchor='w')

        def render():
            box.delete(0, 'end')
            for col in order:
                box.insert('end', self.table.heading(col, 'text'))

        def move(delta):
            selected = box.curselection()
            if selected and 0 <= selected[0] + delta < len(order):
                i = selected[0]
                order[i], order[i + delta] = (order[i + delta], order[i])
                render()
                box.selection_set(i + delta)
        render()
        buttons = tk.Frame(body)
        buttons.pack(fill='x', pady=8)
        self.button(buttons, tr('ui_4d0bb340a011'), lambda: move(-1)).pack(side='left', padx=4)
        self.button(buttons, tr('ui_9d88821f1448'), lambda: move(1)).pack(side='left', padx=4)

        def save():
            cols = [col for col in order if variables[col].get()]
            if 'account' not in cols:
                cols.insert(0, 'account')
            self.table.configure(displaycolumns=cols)
            self.persist_columns()
            body.winfo_toplevel().destroy()
        self.button(body, tr('ui_e056840d01a0'), save, True).pack(anchor='w')

    def sort_by(self, column):
        self.sort_reverse = not self.sort_reverse if self.sort_column == column else False
        self.sort_column = column
        for name in self.table['columns']:
            text = self.table.heading(name, 'text').rstrip(' ↑↓')
            self.table.heading(name, text=text + (' ↓' if self.sort_reverse else ' ↑') if name == column else text)
        self.filter_accounts()

    def row_order(self):
        keys = {'account': 'username', 'age': 'age', 'connected': 'connected', 'server': 'jobId', 'retry': 'attempts', 'status': 'status'}
        key = keys.get(self.sort_column, 'username')

        def value(item):
            row = item[1]
            v = row.get(key)
            return (v is None, v if isinstance(v, (int, float)) else str(v or '').casefold())
        return sorted(self.rows.items(), key=value, reverse=self.sort_reverse)

    def begin_drag(self, event):
        if self.table.identify_region(event.x, event.y) == 'cell':
            self.drag_start = self.table.identify_row(event.y)
        else:
            self.drag_start = None

    def drag_select(self, event):
        target = self.table.identify_row(event.y)
        rows = list(self.table.get_children())
        if self.drag_start in rows and target in rows:
            i, j = sorted((rows.index(self.drag_start), rows.index(target)))
            self.table.selection_set(rows[i:j + 1])

    def validate_destination(self):
        raw = self.place.get().strip()
        valid = raw.isascii() and raw.isdigit() and (0 < int(raw) < 10 ** 16)
        self.place.config(highlightbackground=self.palette['border'] if valid or not raw else self.palette['error'])
        self.destination_error.config(text='' if valid or not raw else tr('ui_bcc11d82e6c1'))
        if valid or not raw:self.destination_error.grid_remove()
        else:self.destination_error.grid()
        reason = tr('ui_d01b59f8c055') if not self.ids() else tr('ui_56087a9cfb50') if not valid else tr('ui_44b13386cdc7') if self.pending else ''
        for button in (self.open_button, self.reconnect_button):
            button.config(state='disabled' if reason else 'normal')
            button._sk_reason = reason
        has_selection = bool(self.ids())
        for button in (getattr(self, 'profile_button', None), getattr(self, 'heartbeat_button', None)):
            if button is not None and button.winfo_exists():
                disabled = not has_selection or self.pending
                button.config(state='disabled' if disabled else 'normal')
                button._sk_reason = tr('ui_d01b59f8c055') if not has_selection else tr('ui_44b13386cdc7') if self.pending else ''
        return valid

    def show_banner(self, text, action=None, label=tr('ui_bf763df73110')):
        self.banner_text.config(text=text, bg=self.palette['surface'], fg=self.palette['text'])
        self.banner_action.config(text=label, command=action or (lambda: self.banner.pack_forget()))
        self.banner.pack(before=self.tabs, fill='x', pady=(0, 4))
        self.apply_theme(self.theme_choice.get())

    def bind_open_fade(self, window):
        """Fade on each opening, including windows hidden and reused by Tk."""
        pending = None

        def stop(event):
            nonlocal pending
            if event.widget is window and pending is not None:
                window.after_cancel(pending)
                pending = None

        def opened(event):
            nonlocal pending
            if event.widget is not window:
                return
            stop(event)
            reduced = self.ui_prefs.get('animationIntensity') == 'reduzida'
            duration = .090 if reduced else .175
            start_alpha = .78 if reduced else .32
            start = time.perf_counter()

            def frame():
                nonlocal pending
                pending = None
                t = min(1.0, (time.perf_counter() - start) / duration)
                if not self.ui_prefs.get('effectsEnabled', True):
                    t = 1.0
                try:
                    window.attributes('-alpha', 1.0 - (1.0-start_alpha)*(1.0-t)**3)
                except tk.TclError:
                    return
                if t < 1.0:
                    pending = window.after(15, frame)

            frame()

        window.bind('<Map>', opened, add='+')
        window.bind('<Unmap>', stop, add='+')
        window.bind('<Destroy>', stop, add='+')

    def navigate(self, page):
        self.current_page = page
        for title, button in getattr(self, 'sidebar_nav', {}).items():
            active = title == page
            if getattr(button, '_rounded_button', False):
                button.set_palette(self.palette, active=active)
            else:
                button.config(bg=self.palette['primary'] if active else self.palette['surface'],
                              fg='#ffffff' if active else self.palette['muted'])

    def navigate_action(self, page, action):
        self.navigate(page)
        action()

    def show_about(self):
        show_message(self,'showinfo','Sobre o SK Rejoin', 'SK Rejoin\nGerenciamento de contas e monitoramento local.\n\nA lógica de contas, reconexão e heartbeat permanece integrada ao serviço local.', parent=self.root)

    def schedule_remove(self, ids):
        if self.removal_timer:
            self.notice.config(text=tr('ui_e90a2d3a2da3'))
            return
        selected = list(ids)

        def commit():
            self.removal_timer = None
            self.banner.pack_forget()
            self.run('/remove', {'ids': selected})
        self.removal_timer = self.root.after(6000, commit)
        self.show_banner(tr('ui_4c964509b845', p0=len(ids)), self.undo_remove, tr('ui_95d2c5ee416c'))

    def undo_remove(self):
        if self.removal_timer:
            self.root.after_cancel(self.removal_timer)
        self.removal_timer = None
        self.banner.pack_forget()
        self.notice.config(text=tr('ui_44a6acf87d9d'))

    def close_selected(self):
        ids = self.ids()
        if ids and show_message(self,'askyesno',tr('ui_f00fa760c1ff'), tr('ui_e9320a00da98'), parent=self.root):
            self.run('/close', {'ids': ids})

    def command_palette(self):
        body = self.dialog(tr('ui_c1c872c18aa7'))
        query = tk.StringVar()
        field = self.entry(body)
        field.config(textvariable=query)
        field.pack(fill='x', pady=8)
        actions = [(tr('ui_b96eb457a37b'), self.manual_dialog), (tr('ui_535bc78c9148'), self.launch), (tr('ui_64d04acedf37'), lambda: self.action('/reconnect')), (tr('ui_871f24c4cdaf'), self.show_config), (tr('ui_eb4d4196e7cc'), self.heartbeat), (tr('ui_040835e837a6'), self.diagnostic), (tr('ui_cfeb11c07f77'), self.updates), (tr('ui_bea29e92ac2b'), self.history), (tr('ui_318f59b9332a'), self.first_run)]
        if hasattr(self,'features') and self.features.on('library'):actions.append(('Biblioteca',self.features.library))
        tools=getattr(getattr(self,'features',None),'account_tools',None)
        if tools and tools.cfg['advanced'] and not self.features.hidden_data:
            actions.extend(('Visão · '+name,lambda text=q:tools.view(text)) for name,q in tools.cfg['views'].items())
        box = tk.Listbox(body, height=10)
        box.pack(fill='both', expand=True)
        matched = []

        def update(*args):
            matched[:] = [(name, action) for name, action in actions if query.get().casefold() in name.casefold()]
            box.delete(0, 'end')
            for name, _ in matched:
                box.insert('end', name)

        def execute(event=None):
            if box.curselection():
                action = matched[box.curselection()[0]][1]
                body.winfo_toplevel().destroy()
                action()
        query.trace_add('write', update)
        box.bind('<Double-1>', execute)
        box.bind('<Return>', execute)
        update()
        field.focus_set()

    def first_run(self):
        body = self.dialog(tr('ui_318f59b9332a'))
        self.label(body, tr('ui_630299cf4c17'), color=self.palette['muted']).pack(anchor='w', pady=4)
        for number, title, description, action in [('01', tr('ui_b96eb457a37b'), tr('ui_4d93ea693951'), self.manual_dialog), ('02', tr('ui_f2dc1a1b556c'), tr('ui_173a6a44d98b'), self.toggle_controls), ('03', tr('ui_776841b4216d'), tr('ui_9d1591c23be4'), self.heartbeat), ('04', tr('ui_c24ce0a9687f'), tr('ui_be4c5a0819dd'), self.connection_details)]:
            card = tk.Frame(body, padx=12, pady=8)
            card.pack(fill='x', pady=4)
            self.label(card, number + '  ' + title, bold=True).pack(anchor='w')
            self.label(card, description, wrap=490, color=self.palette['muted']).pack(anchor='w', pady=4)
            self.button(card, title, action).pack(anchor='w')

        def finish():
            self.ui_prefs['onboarded'] = True
            self.persist_ui()
            body.winfo_toplevel().destroy()
        self.button(body, tr('ui_c5500ee5cec4'), finish).pack(anchor='w', pady=8)

    def hide_tooltip(self):
        if self.tip_after:
            self.root.after_cancel(self.tip_after)
            self.tip_after = None
        if self.tip:
            self.tip.destroy()
            self.tip = None

    def row_tooltip(self, event):
        self.hide_tooltip()
        identity = self.table.identify_row(event.y)
        if not identity:
            return
        row = self.rows.get(identity, {})
        text = self.truncated_cell(event)
        if text and hasattr(self,'features'):text=self.features.text(text)
        if not text:
            return
        x, y = (event.x_root, event.y_root)

        def show():
            self.tip = tk.Toplevel(self.root)
            self.tip.overrideredirect(True)
            self.tip.geometry(f'+{x + 12}+{y + 14}')
            tk.Label(self.tip, text=text, bg=self.palette['surface'], fg=self.palette['text'], padx=8, pady=6).pack()
        self.tip_after = self.root.after(650, show)

    def build_ui_sections(self, general, reconnection, appearance, advanced):
        from sk_settings.window import section, switch, ThemeTile
        general = section(self, general, 'Janela e notificações', 'window')
        reconnection = section(self, reconnection, 'Reconexão por conta', 'refresh')
        appearance_page = appearance
        appearance = section(self, appearance, 'Temas', 'palette')
        advanced = section(self, advanced, 'Ferramentas e diagnóstico', 'sliders')
        self.theme_choice = tk.StringVar(value='dark_premium')
        if not self.preferences_view:
            self.label(general, tr('ui_915433de0f6c'), size=14, bold=True).pack(anchor='w', padx=16, pady=12)
        self.label(general, tr('ui_b5522d69bdcb'), wrap=630).pack(anchor='w', padx=16, pady=4)
        self.minimize_option = tk.BooleanVar(value=True)

        def minimize():
            self.ui_prefs['minimizeToTray'] = self.minimize_option.get()
            self.persist_ui()
        switch(self, general, text=tr('ui_120f4fd08e81'), variable=self.minimize_option, command=minimize).pack(fill='x', anchor='w', padx=16, pady=8)
        self.settings_button(general, tr('ui_e4aab1a357fe'), self.first_run).pack(anchor='w', padx=16, pady=8)
        self.notify_option = tk.BooleanVar(value=False)

        def notify():
            self.ui_prefs['notifications'] = self.notify_option.get()
            self.persist_ui()
        switch(self, general, text=tr('ui_edf8010ccd34'), variable=self.notify_option, command=notify).pack(fill='x', anchor='w', padx=16, pady=6)
        if not self.preferences_view:
            self.label(reconnection, tr('ui_c0e8b360a6b3'), size=14, bold=True).pack(anchor='w', padx=16, pady=12)
        self.label(reconnection, tr('ui_8cc542df4c1a'), wrap=630).pack(anchor='w', padx=16, pady=8)
        self.settings_button(reconnection, tr('ui_ffb6856e5ba3'), self.toggle_controls, True).pack(anchor='w', padx=16, pady=8)
        if not self.preferences_view:
            self.label(appearance, 'Aparência', size=14, bold=True).pack(anchor='w', padx=16, pady=(12, 4))
        self.label(appearance, 'Selecione um tema para aplicar e salvar imediatamente.', color=self.palette['muted'], wrap=630).pack(anchor='w', padx=16, pady=(0, 8))
        self.preview_strip = tk.Canvas(appearance, height=64, highlightthickness=0)
        self.preview_strip.pack(fill='x',padx=16,pady=4)
        self.preview_strip.bind('<Configure>',lambda e:self.draw_sample())
        tiles = tk.Frame(appearance)
        tiles.pack(fill='x', padx=12)
        for col in range(4):
            tiles.columnconfigure(col, weight=1, uniform='palette')
        self.theme_cards = {}
        for mode, title, description in (
            ('violet', 'Violeta', 'A identidade principal: fundo noturno e destaque violeta.'),
            ('blue', 'Azul', 'Destaques azuis sobre superfícies escuras.'),
            ('mint', 'Menta', 'Destaques verde-menta e contraste suave.'),
            ('pink', 'Rosa', 'Destaques rosa com cartões escuros.'),
            ('red','Vermelho',''), ('orange','Laranja',''),
            ('black', 'Preto e branco', 'Tema monocromático de alto contraste.'),
            ('white', 'Branco e preto', 'Tema claro com superfícies limpas.'),
        ):
            if self.preferences_view:
                v = self.preferences_view
                tile = ThemeTile(tiles, v.t, v.m, 'Verde menta' if mode=='mint' else title,
                                 False, lambda _, key=mode: self.choose_theme(key))
                self.theme_cards[mode] = tile
                continue
            card = tk.Frame(tiles, padx=5, pady=5, highlightthickness=1)
            i = len(self.theme_cards)
            card.grid(row=i//4,column=i%4,padx=4,pady=4,sticky='ew')
            swatch = tk.Frame(card,height=26,cursor='hand2')
            swatch.pack(fill='x')
            swatch.bind('<Button-1>', lambda e,m=mode:self.choose_theme(m))
            preview = [(swatch,'surface' if mode in ('black','white') else 'primary')]
            title_label = tk.Label(card,text=title,font=('Segoe UI',9,'bold'))
            title_label.pack()
            desc_label = tk.Label(card,text=description)
            select = self.settings_button(card,'Aplicar',lambda m=mode:self.choose_theme(m))
            select.pack(fill='x')
            self.theme_cards[mode] = (card, preview, title_label, desc_label, select)
        if self.preferences_view:
            def arrange(event):
                count = 4 if event.width >= self.preferences_view.m.p(470) else 2
                for col in range(4):
                    tiles.columnconfigure(col, weight=int(col<count), uniform='palette' if col<count else '')
                for i, tile in enumerate(self.theme_cards.values()):
                    tile.grid(row=i//count, column=i%count, sticky='ew', padx=3, pady=3)
            tiles.bind('<Configure>', arrange)
            for i, tile in enumerate(self.theme_cards.values()):
                tile.grid(row=i//4, column=i%4, sticky='ew', padx=3, pady=3)
            self.label(appearance, 'Cor personalizada  •  #RRGGBB', color=self.palette['muted']).pack(anchor='w', padx=16)
        custom_row = tk.Frame(appearance)
        custom_row.pack(fill='x', padx=16, pady=(10, 4))
        if not self.preferences_view: self.label(custom_row, 'Cor personalizada  •  #RRGGBB', color=self.palette['muted']).pack(side='left')
        self.custom_accent = tk.Entry(custom_row, width=10)
        self.custom_accent.insert(0, self.ui_prefs.get('customAccent', '#8B5CF6'))
        self.custom_accent.pack(side='left', padx=(10, 6), ipady=4)
        self.apply_hex_button = self.settings_button(custom_row, 'Aplicar HEX', self.apply_custom_accent, True)
        self.apply_hex_button.pack(side='left')
        self.custom_accent.bind('<Return>', lambda event: self.apply_custom_accent())
        from tkinter import colorchooser
        def draft(value):
            self.custom_accent.delete(0,'end')
            self.custom_accent.insert(0,value)
            preview_hex()
        def preview_hex(event=None):
            value='#'+self.custom_accent.get().strip().removeprefix('#')
            if re.fullmatch(r'#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})',value):
                sample.config(bg=value)
                self.draw_sample(value)
        def picker():
            chosen=colorchooser.askcolor(parent=self.settings_window,initialcolor=sample.cget('bg'))[1]
            if chosen: draft(chosen)
        sample=tk.Button(custom_row,width=3,relief='flat',command=picker)
        sample.pack(side='left',padx=6)
        self.sample_color=sample
        self.custom_accent.bind('<KeyRelease>',preview_hex)
        sample.bind('<Map>',preview_hex)
        if self.preferences_view:
            self.applied_color = self.label(appearance, '', size=9, bold=True)
            self.applied_color.pack(anchor='w', padx=16, pady=(3,6))
        self.settings_button(custom_row,'Cancelar',lambda:draft(self.ui_prefs.get('customAccent','#8B5CF6'))).pack(side='left')
        appearance = section(self, appearance_page, 'Efeitos e cartões', 'sliders')
        self.effects_option = tk.BooleanVar(value=self.ui_prefs.get('effectsEnabled', True))
        switch(self, appearance, text='Ativar efeitos visuais e feedback hover', variable=self.effects_option,
                       command=self.save_visual_options).pack(fill='x', anchor='w', padx=16, pady=(10, 2))
        self.label(appearance, 'Intensidade do feedback', color=self.palette['muted']).pack(anchor='w', padx=16, pady=(5, 0))
        self.animation_choice = tk.StringVar(value=self.ui_prefs.get('animationIntensity', 'suave'))
        intensity = ttk.Combobox(appearance, textvariable=self.animation_choice, state='readonly', width=18, values=('Reduzida', 'Suave'))
        if self.animation_choice.get() not in ('Reduzida', 'Suave'):
            self.animation_choice.set('Suave')
        intensity.pack(anchor='w', padx=16, pady=4)
        intensity.bind('<<ComboboxSelected>>', lambda event: self.save_visual_options())
        self.add_card_options(appearance)
        def confirm_reset():
            if show_message(self,'askyesno','Aparência','Restaurar a aparência padrão?',parent=self.settings_window):
                self.reset_visual_options()
        self.settings_button(appearance, 'Restaurar aparência padrão', confirm_reset).pack(anchor='w', padx=16, pady=8)
        self.settings_button(appearance, tr('ui_faa03560c030'), self.column_dialog).pack(anchor='w', padx=16, pady=8)
        self.refresh_appearance_cards()
        if not self.preferences_view:
            self.label(advanced, tr('ui_d73dd1539db1'), size=14, bold=True).pack(anchor='w', padx=16, pady=12)
        for title, action in [(tr('ui_41c95b03ecdf'), self.diagnostic), (tr('ui_7e96f97a3fbf'), self.auth_check), (tr('ui_fef9495ee515'), self.history), (tr('ui_cfeb11c07f77'), self.updates), (tr('ui_eb4d4196e7cc'), self.heartbeat)]:
            self.settings_button(advanced, title, action).pack(anchor='w', padx=16, pady=5)

    def draw_sample(self, accent=None):
        c=self.preview_strip
        p=self.palette
        color=accent or p['primary']
        if len(color)==4:color='#'+''.join(ch*2 for ch in color[1:])
        self.sample_color.config(bg=color)
        c.config(bg=p['surface'])
        c.delete('all')
        width=c.winfo_width()
        from ui_deck import rounded,label
        label(c,14,19,'Prévia ao vivo',p['text'],14,True)
        label(c,14,42,'Contas',p['muted'],12)
        c.create_line(14,57,84,57,width=3,fill=color)
        rounded(c,150,8,width-310,48,p['alternate'],color)
        c.create_oval(164,28,172,36,fill=p['success'],outline='')
        label(c,182,32,'Conta de exemplo',p['text'],12)
        rounded(c,width-150,12,134,40,color,color)
        label(c,width-83,32,'Entrar no jogo',theme.readable_ink(color),13,True,'center')

    def refresh_appearance_cards(self):
        if hasattr(self,'sample_color'): self.draw_sample()
        if hasattr(self, 'applied_color'):
            self.applied_color.config(text='Cor aplicada  ·  '+self.palette['primary'].upper(),
                                      fg=self.palette['text'], bg=self.palette['surface'])
        for mode, card_data in getattr(self, 'theme_cards', {}).items():
            if getattr(self, 'preferences_view', None):
                card_data.selected = self.theme_choice.get() == mode
                card_data.draw()
                continue
            card, preview, title, description, button = card_data
            palette = theme.PALETTES[mode]
            selected = self.theme_choice.get() == mode
            card.config(bg=self.palette['elevated'], highlightbackground=self.palette['primary'] if selected else self.palette['border'])
            for swatch, token in preview:
                swatch.config(bg=palette[token])
            title.config(bg=self.palette['elevated'], fg=self.palette['text'])
            description.config(bg=self.palette['elevated'], fg=self.palette['muted'])
            button.config(text='Selecionado' if selected else 'Aplicar')

    def add_card_options(self,parent):
        def background():
            from tkinter import filedialog
            path=filedialog.askopenfilename(parent=self.settings_window,filetypes=[('Imagem','*.png *.jpg *.jpeg *.webp')])
            if path:
                self.ui_prefs['backgroundV1']=path
                self.save_cards()
        self.settings_button(parent,'Escolher imagem de fundo da grade',background).pack(anchor='w',padx=16,pady=6)
        self.visual_scales={}
        for key,title,lo,hi,default in [('radius','Arredondamento',0,28,14),('density','Altura dos cartões',90,145,104),('font','Tamanho da fonte nos cartões',12,18,15),('shadow','Sombras',0,100,30),('glass','Transparência dos cartões',0,80,0),('blur','Desfoque do fundo',0,20,4),('dim','Escurecimento do fundo',0,90,40)]:
            group=tk.Frame(parent)
            group.pack(fill='x',padx=16,pady=3)
            self.label(group,title).pack(side='left')
            slider=tk.Scale(group,from_=lo,to=hi,orient='horizontal',length=220,bd=0,highlightthickness=0)
            slider.set(default)
            slider.pack(side='right')
            self.visual_scales[key]=(slider,default)
            slider.bind('<ButtonRelease-1>',lambda e:self.save_cards())
            slider.bind('<KeyRelease>',lambda e:self.save_cards())

    def save_cards(self):
        self.ui_prefs['cardsV1']={key:widget.get() for key,(widget,_) in self.visual_scales.items()}
        self.persist_ui()
        self.deck.update()

    def save_visual_options(self):
        self.ui_prefs['effectsEnabled'] = bool(self.effects_option.get())
        self.ui_prefs['animationIntensity'] = 'reduzida' if self.animation_choice.get() == 'Reduzida' else 'suave'
        self.persist_ui()
        self.apply_theme(self.theme_choice.get())

    def reset_visual_options(self):
        for widget,default in self.visual_scales.values():widget.set(default)
        self.ui_prefs.pop('backgroundV1',None)
        self.save_cards()
        self.effects_option.set(True)
        self.animation_choice.set('Suave')
        self.ui_prefs.update(effectsEnabled=True, animationIntensity='suave', customAccent='#8B5CF6')
        if hasattr(self, 'custom_accent'):
            self.custom_accent.delete(0, 'end')
            self.custom_accent.insert(0, '#8B5CF6')
        self.choose_theme('violet')
        self.persist_ui()

    def find_setting(self, query):
        if getattr(self, 'preferences_view', None):
            self.preferences_view.query.set(query)
            return
        query = query.strip().casefold()
        if not query:
            return

        def texts(widget):
            result = []
            try:
                result.append(widget.cget('text'))
            except tk.TclError:
                pass
            for child in widget.winfo_children():
                result.extend(texts(child))
            return result
        for tab in self.config_sections.tabs():
            widget = self.root.nametowidget(tab)
            if query in ' '.join(texts(widget)).casefold() or query in self.config_sections.tab(tab, 'text').casefold():
                self.config_sections.select(tab)
                return

    def close_config(self):
        if self.ui_config_dirty and (not show_message(self,'askyesno',tr('ui_c068d5ebc43c'), tr('ui_3f1124bfe4ec'), parent=self.settings_window)):
            return
        self.ui_config_dirty = False
        self.settings_window.withdraw()
        callback = getattr(self, 'on_temporary_dialog_closed', None)
        if callback:
            callback()

    def mark_config_clean(self):
        self.ui_config_dirty = False

    def add_tray_actions(self, hide):
        self.tray_hide = hide

    def reconnect_all(self):
        self.search.set('')
        self.state_filter.set(tr('ui_8a3c3440366a'))
        self.filter_accounts()
        self.select_all()
        self.action('/reconnect')

    def icon_key(self, row):
        return {'loading':'busy','block':'warning'}.get(semantic_state(row),semantic_state(row))

    def load_ui_icons(self):
        from pathlib import Path
        import sys
        assets = Path(getattr(sys, '_MEIPASS', Path(__file__).parent))
        size = 24 if self.ui_scale >= 1.5 else 20 if self.ui_scale >= 1.25 else 16
        target_size=round(16*self.ui_scale)

        def load():
            try:import PIL.ImageDraw
            except ImportError:return
            from ui_icons import render_icon
            values = {}
            for mode in ('classic','violet','blue','mint','pink','red','orange','black','white'):
                for state in ('online','offline','busy','error','warning'):
                    values[mode,state]=render_icon(state,target_size,theme.PALETTES[mode])
            try:
                values['brand'] = (assets / 'artwork' / 'header.png').read_bytes()
            except OSError:
                pass
            self.events.put((self.icons_ready, values, None))
        Thread(target=load, daemon=True).start()

    def icons_ready(self, values, error):
        self.icons = {}
        for key, data in values.items():
            try:
                self.icons[key] = tk.PhotoImage(master=self.root, data=data, format='png')
            except tk.TclError:
                continue
        # The window and taskbar retain the multi-resolution sk.ico set by Desktop.
        self.refresh_icon_rows()
        self.refinement_icons_ready()

    def refresh_icon_rows(self):
        mode = self.theme_choice.get()
        if mode == 'custom': mode = 'violet'
        if mode not in ('classic','violet','blue','mint','pink','red','orange','black','white'): mode = 'violet'
        for identity, row in self.rows.items():
            image = self.icons.get((mode, self.icon_key(row)))
            if image:
                self.table.item(identity, image=image)

    def destination_history(self, event=None):
        menu = tk.Menu(self.root, tearoff=False)
        for place in self.ui_prefs.get('destinations', []):

            def select(value=place):
                self.place.delete(0, 'end')
                self.place.insert(0, str(value))
                self.validate_destination()
            menu.add_command(label=str(place), command=select)
        if not self.ui_prefs.get('destinations'):
            menu.add_command(label=tr('ui_7e06dcb79642'), state='disabled')
        menu.tk_popup(self.place.winfo_rootx(), self.place.winfo_rooty() + self.place.winfo_height())
        menu.grab_release()
        return 'break'

    def install_tooltip(self, widget, text):

        def enter(event):
            self.hide_tooltip()

            def show():
                value = text() if callable(text) else text
                if not value:
                    return
                self.tip = tk.Toplevel(self.root)
                self.tip.overrideredirect(True)
                self.tip.geometry(f'+{event.x_root + 12}+{event.y_root + 14}')
                tk.Label(self.tip, text=value, bg=self.palette['surface'], fg=self.palette['text'], padx=8, pady=6, wraplength=300, justify='left').pack()
            self.tip_after = self.root.after(500, show)
        widget.bind('<Enter>', enter, add='+')
        widget.bind('<Leave>', lambda event: self.hide_tooltip(), add='+')

    def presentation_error(self, code):
        return {279: tr('ui_ef352caf7fcf'), 773: tr('ui_81afd13aac1e'), 403: tr('ui_f7ddd2bce342'), 415: tr('ui_8abf7910dd15'), 429: tr('ui_7f74710ed8f2')}.get(code, '')

    def reset_section(self, name):
        fields = {tr('ui_6291b22cc048'): [(self.rejoin_delay, '20'), (self.max_attempts, '3'), (self.profile_fps, '10'), (self.dimensions['limit'], '2'), (self.dimensions['width'], '320'), (self.dimensions['height'], '240')], tr('ui_fe22d91274fc'): [(self.opt_fps, '10'), (self.opt_folder, '')]}
        for field, value in fields.get(name, []):
            field.delete(0, 'end')
            field.insert(0, value)
        if name == tr('ui_8ecb9f1828bd'):
            self.choose_theme('dark')
        if name == tr('ui_b6748d4ef8da'):
            self.minimize_option.set(True)
            self.notify_option.set(False)
            self.ui_prefs.update(minimizeToTray=True, notifications=False)
            self.persist_ui()
        self.ui_config_dirty = bool(fields.get(name))
        self.notice.config(text=tr('ui_f0b99c702350'))

    def show_timeline(self, body, steps):
        for title, detail, status in steps:
            card = tk.Frame(body, padx=10, pady=6)
            card.pack(fill='x', pady=3)
            symbol = '✓' if status is True else '!' if status is False else '○'
            color = self.palette['success'] if status is True else self.palette['error'] if status is False else self.palette['muted']
            self.label(card, symbol + '  ' + title, bold=True, color=color).pack(anchor='w')
            self.label(card, detail, wrap=520, color=self.palette['muted']).pack(anchor='w', pady=2)

    def calibrate_content_size(self, attempt=0):
        width, height = self.initial_content_size
        actual = (self.root.winfo_width(), self.root.winfo_height())
        if actual == (width, height) or attempt >= 3:
            return
        import re
        match = re.match('(\\d+)x(\\d+)', self.root.geometry())
        if match:
            requested_width, requested_height = map(int, match.groups())
            self.root.geometry(f'{requested_width + width - actual[0]}x{requested_height + height - actual[1]}')
            self.root.after_idle(lambda: self.calibrate_content_size(attempt + 1))

    @staticmethod
    def row_has_error(row):
        status = row.get('status', '').casefold()
        return bool(row.get('errorCode')) or any((word in status for word in ('erro', 'recusad', 'falhou')))

    def update_footer(self):
        self.render_footer()
        if hasattr(self, 'footer_selection'):
            errors = sum((self.row_has_error(row) for row in self.rows.values()))
            self.footer_selection.config(text=tr('ui_df71a54f3933', p0=len(self.ids()), p1=errors))

    def close_profile(self):
        if self.profile_dirty:
            if not show_message(self,'askyesno',tr('ui_c068d5ebc43c'), tr('ui_15eb9e738bf3'), parent=self.profile_window):
                return
            self.profile_dirty = False
            self.load_profile()
        self.profile_window.withdraw()

