"""Desktop interface for the local Rejoin Desk service."""
from ui_text import tr,display
from features.dialogs import notify as show_message
import json
import os
import time
from pathlib import Path
from tempfile import NamedTemporaryFile
import accounts
import theme
from ui_workspace import WorkspaceUI
from ui_refinement import semantic_state, status_text
from heartbeat.health import recent
from queue import Empty, Queue
from threading import Event, Thread
import tkinter as tk
from tkinter import messagebox, ttk, filedialog
from urllib.error import HTTPError
from urllib.request import ProxyHandler, Request, build_opener
BG, PANEL, LINE, TEXT, MUTED, MINT = ('#242424', '#2d2d2d', '#505050', '#eeeeee', '#bcbcbc', '#82b5f2')

class Desktop(WorkspaceUI):

    def __init__(self, root, port, key, assets, settings):
        import ui_preferences
        self.ui_prefs = dict(ui_preferences.DEFAULTS)
        self.palette = dict(theme.DARK_PREMIUM)
        self.settings_buttons = []
        self.root, self.port, self.key = (root, port, key)
        icon_path = Path(assets) / 'artwork' / 'sk.ico'
        if icon_path.is_file():
            try:
                root.iconbitmap(default=str(icon_path))
            except tk.TclError:
                pass
        self.events = Queue()
        self.refreshing = False
        self.rows = {}
        self.state = {}
        self.pending = False
        self.economy = bool(settings.get('economy'))
        root.title(tr('ui_4176882510c1'))
        scale = theme.scale_for(root)
        self.ui_scale = scale
        area_x, area_y, area_width, area_height = theme.work_area(root)
        requested_width, requested_height = (round(1280 * scale), round(760 * scale))
        width, height = requested_width, requested_height
        width = min(width, area_width - 40)
        height = min(height, area_height - 80)
        self.initial_content_size = (width, height)
        self.compact_layout = width <= round(1000 * scale)
        self.condensed_navigation = width < requested_width
        root.geometry(f'{width}x{height}{area_x + 20:+d}{area_y + 20:+d}')
        root.minsize(min(round(960 * scale), area_width - 40), min(round(600 * scale), area_height - 80))
        root.configure(bg=BG)
        root.option_add('*Font', ('Segoe UI', 9))
        style = ttk.Style(root)
        style.theme_use('clam')
        style.configure(tr('ui_d78dca84fb22'), background=PANEL, fieldbackground=PANEL, foreground=TEXT, rowheight=20, borderwidth=1, bordercolor=LINE, lightcolor=LINE, darkcolor=LINE, font=('Segoe UI', 9))
        style.configure('Treeview.Heading', background='#383838', foreground=TEXT, relief='raised', padding=(4, 3), font=('Segoe UI', 9))
        style.map(tr('ui_d78dca84fb22'), background=[('selected', '#3b587b')], foreground=[('selected', '#ffffff')])
        style.configure('TNotebook', background=BG, borderwidth=0, bordercolor=LINE, lightcolor=LINE, darkcolor=LINE)
        style.configure('Workspace.TNotebook', background=BG, borderwidth=0, bordercolor=LINE, lightcolor=LINE, darkcolor=LINE)
        style.configure('TNotebook.Tab', background='#303030', foreground=TEXT, padding=(15, 5))
        style.map('TNotebook.Tab', background=[('selected', '#464646')], foreground=[('selected', TEXT)])
        style.configure('TCombobox', background=LINE, fieldbackground='#202020', foreground=TEXT, arrowcolor=TEXT, bordercolor=LINE, lightcolor=LINE, darkcolor=LINE, padding=3)
        style.map('TCombobox', fieldbackground=[('readonly', '#202020')], foreground=[('readonly', TEXT)])
        for direction in (tr('ui_4b937cc841d8'), tr('ui_4f57a1ce99e6')):
            style.configure(direction + '.TScrollbar', background='#454545', troughcolor=BG, bordercolor=LINE, lightcolor=LINE, darkcolor=LINE, arrowsize=13, borderwidth=0)
        self.compact = True
        self.workspace = workspace = tk.Frame(root, bg=BG)
        workspace.pack(fill='both', expand=True, padx=8, pady=8)
        workspace.grid_rowconfigure(0, weight=1)
        workspace.grid_columnconfigure(0, weight=1)
        self.app_shell = tk.Frame(workspace, bg=BG)
        self.app_shell.grid(row=0, column=0, sticky='nsew')
        self.app_shell.grid_rowconfigure(2, weight=1)
        self.app_shell.grid_columnconfigure(0, weight=1)
        self.nav_bar = tk.Frame(self.app_shell, bg=PANEL, padx=4,pady=4)
        self.nav_bar.grid(row=1,column=0,sticky='ew',pady=(0,8))
        self.sidebar_brand = tk.Label(self.nav_bar)
        self.sidebar_subtitle = tk.Label(self.nav_bar)
        self.sidebar_nav = {}
        for title, glyph, action in [('Contas', '⌂', lambda: self.navigate('Contas')),
                                     ('Diagnóstico', '▥', lambda: self.navigate_action('Diagnóstico', self.diagnostic)),
                                     ('Atividade', '◷', lambda: self.navigate_action('Atividade', self.history)),
                                     ('Atualizações', '◴', lambda: self.navigate_action('Atualizações', self.updates)),
                                     ('Configurações', '⚙', lambda: self.navigate_action('Configurações', self.show_config)),
                                     ('Sobre', 'ⓘ', lambda: self.navigate_action('Sobre', self.show_about))]:
            nav = self.rounded_button(self.nav_bar, f'{glyph}   {display(title)}', action, nav=True,
                                      height=round(36*scale))
            nav._sk_nav_title = title
            nav.pack(side='left',fill='x',expand=True,padx=2)
            self.sidebar_nav[title] = nav
        theme_area = tk.Frame(self.nav_bar, bg=PANEL)
        theme_area.pack(side='right',padx=3)
        self.sidebar_theme_label = tk.Label(theme_area, text='TEMA  /  VIOLETA', bg=PANEL, fg=MUTED,
                                            font=('Segoe UI', 8, 'bold'), anchor='w')

        dots = tk.Frame(theme_area, bg=PANEL)
        dots.pack(fill='x')
        self.theme_dots = []
        for mode, title in [('violet','Violeta'),('blue','Azul'),('mint','Menta'),
                            ('pink','Rosa'),('black','Preto'),('white','Branco')]:
            dot = tk.Button(dots, text='●', font=('Segoe UI Symbol', 10), width=1, padx=0, pady=0,
                            bd=0, relief='flat', cursor='hand2', bg=PANEL,
                            command=lambda m=mode: self.choose_theme(m))
            dot._sk_theme_mode = mode
            dot.pack(side='left', padx=(0, 3))
            self.theme_dots.append(dot)
            self.install_tooltip(dot, title)
        self.main_area = tk.Frame(self.app_shell, bg=BG)
        self.main_area.grid(row=2, column=0, sticky='nsew')
        menubar = tk.Menu(root, tearoff=False, bg=PANEL, fg=TEXT, activebackground='#3b587b', activeforeground='white')
        accounts_menu = tk.Menu(menubar, tearoff=False, bg=PANEL, fg=TEXT)
        for title, action in ((tr('ui_9e77511a41de'), self.password_dialog), (tr('ui_3b85b826d713'), self.import_dialog), (tr('ui_8366d72b4661'), self.select_all), (tr('ui_b6ae7ef07df1'), self.remove)):
            accounts_menu.add_command(label=display(title), command=action)
        accounts_menu.add_separator()
        accounts_menu.add_command(label=display(tr('export_cookie_menu')), command=lambda: self.export_account('cookie'))
        accounts_menu.add_command(label=display(tr('export_combined_menu')), command=lambda: self.export_account('combined'))
        accounts_menu.add_separator()
        accounts_menu.add_command(label=display(tr('ui_8041ee4c59fa')), command=root.destroy)
        menubar.add_cascade(label=display(tr('ui_88235861896f')), menu=accounts_menu)
        utilities = tk.Menu(menubar, tearoff=False, bg=PANEL, fg=TEXT)
        for title, action in ((tr('ui_eb4d4196e7cc'), self.heartbeat), (tr('ui_bea29e92ac2b'), self.history), (tr('ui_7e96f97a3fbf'), self.auth_check), (tr('ui_040835e837a6'), self.diagnostic), (tr('ui_7c87e63a566b'), self.fps_dialog), (tr('ui_05744e4e7ae0'), self.show_optimization), (tr('ui_cfeb11c07f77'), self.updates)):
            utilities.add_command(label=display(title), command=action)
        menubar.add_cascade(label=display(tr('ui_04bf24f351a0')), menu=utilities)
        view_menu = tk.Menu(menubar, tearoff=False, bg=PANEL, fg=TEXT)
        view_menu.add_command(label=display(tr('ui_1326845d5435')), command=self.toggle_compact)
        view_menu.add_command(label=display(tr('ui_782a015bd0fa')), command=self.toggle_controls)
        self.detail_columns = tk.BooleanVar(value=False)
        view_menu.add_checkbutton(label=display(tr('ui_b430235815cd')), variable=self.detail_columns, command=self.set_list_columns)
        menubar.add_cascade(label=display(tr('ui_46b613becea0')), menu=view_menu)
        menubar.add_command(label=display(tr('ui_871f24c4cdaf')), command=self.show_config)
        self.menubar = menubar
        style.layout('Workspace.TNotebook.Tab', [])
        self.tabs = ttk.Notebook(self.main_area, style='Workspace.TNotebook')
        self.tabs.pack(fill='both', expand=True)
        sessions = tk.Frame(self.tabs, bg=BG)
        self.settings_window = tk.Toplevel(root, bg=BG)
        self.bind_open_fade(self.settings_window)
        self.settings_window.withdraw()
        self.settings_window.title(tr('ui_825308c10694'))
        self.settings_window.geometry(f'{min(round(900 * scale), area_width - 60)}x{min(round(640 * scale), area_height - 100)}{area_x + 24:+d}{area_y + 24:+d}')
        self.settings_window.transient(root)
        self.settings_window.protocol('WM_DELETE_WINDOW', self.close_config)
        config = tk.Frame(self.settings_window, bg=BG)
        config.pack(fill='both', expand=True)
        self.tabs.add(sessions, text=tr('ui_88235861896f'))
        if hasattr(root,'sk_progress'):root.sk_progress()
        self.build_config(config, settings)
        if hasattr(root,'sk_progress'):root.sk_progress()
        def mark_edit(event):
            if not self.preferences_view or event.widget is not self.preferences_view.search.entry:
                self.ui_config_dirty = True
        self.settings_window.bind('<KeyRelease>', mark_edit, add='+')
        self.notice = self.label(self.main_area, tr('ui_5de7f226e47e'), size=8, color=MUTED, wrap=0)
        self.notice.pack(before=self.tabs, side='bottom', fill='x', pady=(2, 0))
        self.toolbar = toolbar = tk.Frame(sessions, bg=BG)
        toolbar.pack(side='bottom', fill='x', pady=(3, 0))
        add_group = tk.Frame(toolbar, bg=BG)
        add_group.pack(side='left', padx=(0, 5))
        self.add_button = self.button(add_group, tr('ui_b96eb457a37b'), self.manual_dialog)
        self.add_button.pack(side='left')
        self.add_arrow = tk.Menubutton(add_group, text='▾', bg='#414141', fg=TEXT, activebackground='#555555', activeforeground=TEXT, relief='raised', bd=1, padx=5, pady=2, cursor='hand2', direction='above')
        self.add_arrow.pack(side='left')
        self.add_menu = tk.Menu(self.add_arrow, tearoff=False, bg=PANEL, fg=TEXT)
        self.add_menu.add_command(label=display(tr('ui_d8cf60d31b95')), command=self.manual_dialog)
        self.add_menu.add_command(label=display(tr('ui_e8bfe534e6f3')), command=self.password_dialog)
        self.add_menu.add_command(label=display(tr('ui_524cf50b5df5')), command=self.import_dialog)
        self.add_arrow.configure(menu=self.add_menu)
        for title, action in ((tr('ui_4bd4ea834263'), self.remove), (tr('ui_8366d72b4661'), self.select_all), (tr('ui_6dd94e23a8f9'), self.connection_details)):
            self.button(toolbar, title, action).pack(side='left', padx=(0, 5))
        self.button(toolbar, tr('ui_871f24c4cdaf'), self.show_config).pack(side='right')
        content = tk.Frame(sessions, bg=BG)
        content.pack(fill='both', expand=True)
        content.columnconfigure(0, weight=7, minsize=340 if self.compact_layout else 460)
        content.columnconfigure(1, weight=0)
        content.rowconfigure(0, weight=1)
        accounts_panel = tk.Frame(content, bg=BG)
        accounts_panel.grid(row=0, column=0, sticky='nsew', padx=(0, 8))
        metrics = tk.Frame(accounts_panel, bg=BG)
        metrics.pack(side='top', fill='x', pady=(0, 4 if self.compact_layout else 6))
        self.metrics_frame = metrics
        for column in range(3):
            metrics.columnconfigure(column, weight=1, uniform='metric')
        self.metrics = []
        self.metric_cards = []
        for column, (title, color) in enumerate((('Contas', '#548CFF'), ('Ativas', '#35D69A'), ('Erros', '#F16B78'))):
            card = tk.Frame(metrics, bg=PANEL, padx=9 if self.compact_layout else 13, pady=3 if self.compact_layout else 6, highlightthickness=1, highlightbackground=LINE)
            card.grid(row=0, column=column, sticky='ew', padx=(0, 6))
            title_label = self.label(card, title, size=8 if self.compact_layout else 10, color=MUTED)
            value = self.label(card, '—', size=13 if self.compact_layout else 17, color=color, bold=True)
            title_label.pack(side='left', anchor='center')
            value.pack(side='right', anchor='center')
            self.metrics.append(value)
            self.metric_cards.append(card)
        filters = tk.Frame(accounts_panel, bg=BG)
        self.filters_frame = filters
        self.accounts_heading = self.label(filters, 'Gerenciamento de contas', size=9 if self.compact_layout else 11, bold=True)
        self.accounts_heading.pack(side='left', padx=(0, 7))
        self.label(filters, '⌕', size=11).pack(side='left', padx=(0, 3))
        self.search = tk.StringVar()
        self.search_field = self.entry(filters)
        self.search_field.configure(textvariable=self.search)
        self.search_field.pack(side='left', fill='x', expand=True, ipady=3, padx=(0, 6))
        self.state_filter = tk.StringVar(value=tr('ui_8a3c3440366a'))
        chooser = ttk.Combobox(filters, textvariable=self.state_filter, state='readonly', width=10 if self.compact_layout else 13, values=(tr('ui_8a3c3440366a'), tr('ui_0c661608c587'), tr('ui_b419880b4c70'), tr('ui_09763d9fa8a7'), tr('ui_0748e2f5bdcf'), tr('ui_ead8eeb4740e'), 'Desconectadas'))
        chooser.pack(side='right')
        filters.pack(fill='x', pady=(0, 5))
        info = tk.Frame(accounts_panel, bg=BG)
        self.search_hint = self.label(info, tr('ui_9f7234ef3411'), size=8, color=MUTED)
        self.search_hint.pack(side='left')
        self.selection_info = self.label(info, tr('ui_2e5298fd2ee8'), size=8, color=MUTED)
        self.selection_info.pack(side='right')
        info.pack(fill='x', pady=(0, 5))
        if self.compact_layout:
            info.pack_forget()
        self.search.trace_add('write', lambda *args: self.filter_accounts())
        chooser.bind('<<ComboboxSelected>>', lambda event: self.filter_accounts())
        table_shell = tk.Frame(accounts_panel, bg=BG)
        table_shell.pack(fill='both', expand=True)
        self.table = ttk.Treeview(table_shell, columns=('account', 'status', 'age', 'connected', 'retry', 'server'), displaycolumns=('account', 'status', 'age'), show='headings', selectmode='extended')
        for column, name, size in (('account', 'Conta', 145), ('status', 'Conexão', 220), ('age', 'Sinal', 50), ('connected', tr('ui_899658e27a6c'), 70), ('retry', tr('ui_6291b22cc048'), 110), ('server', tr('ui_07728991147d'), 100)):
            self.table.heading(column, text=display(name), anchor='w')
            self.table.column(column, width=size, minwidth=100 if column == 'status' else 50, stretch=column == 'status')
        scrollbar = ttk.Scrollbar(table_shell, orient='vertical', command=self.table.yview)
        scrollbar.pack(side='right', fill='y')
        self.table.configure(yscrollcommand=scrollbar.set)
        self.table.pack(fill='both', expand=True)
        horizontal = ttk.Scrollbar(accounts_panel, orient='horizontal', command=self.table.xview)
        horizontal.pack(before=table_shell, side='bottom', fill='x')
        self.horizontal = horizontal
        self.table.configure(xscrollcommand=horizontal.set)
        for tag, color in (('even', '#2d2d2d'), ('odd', '#292929')):
            self.table.tag_configure(tag, background=color)
        for tag, color in (('online', '#b4dbb6'), ('offline', '#bbbbbb'), ('error', '#ffa0a0'), ('block', '#e9ce8d')):
            self.table.tag_configure(tag, foreground=color)
        self.selected_summary = self.label(accounts_panel, tr('ui_d3963af30024'), size=8, color=MUTED, wrap=650)
        self.selected_summary.pack(fill='x', pady=(5, 0))
        if self.compact_layout:
            self.selected_summary.pack_forget()
        self.table.bind('<<TreeviewSelect>>', self.account_selected)
        self.table.bind('<Double-1>', lambda event: self.connection_details())
        self.table.bind('<Button-3>', self.account_context)
        self.table.bind('<Control-c>', lambda event: self.copy_account('username'))
        detail_width = min(350 * scale, width * .29)
        compact_panel = tk.Frame(content, bg=PANEL, width=round(detail_width), padx=7, pady=2, highlightthickness=1, highlightbackground=LINE)
        compact_panel.grid(row=0, column=1, sticky='nsew')
        self.compact_panel = compact_panel
        compact_panel.grid_propagate(False)
        compact_panel.columnconfigure(0, weight=1)
        self.current_account = self.label(compact_panel, tr('ui_6feee3a0e9e0'), size=10, color=TEXT, bold=True, wrap=230)
        self.current_account.grid(row=0, column=0, sticky='ew', pady=(2, 3))
        self.compact_status = self.label(compact_panel, tr('ui_13d8fb6b1ef5'), size=8, color=MUTED, wrap=230)
        self.compact_status.grid(row=1, column=0, sticky='nw', pady=(0, 4))
        self.label(compact_panel, tr('ui_b54da73fef4e'), size=8, color=MUTED).grid(row=2, column=0, sticky='w')
        self.place = self.entry(compact_panel)
        self.place.insert(0, str(settings.get('place', '')))
        self.place.grid(row=3, column=0, sticky='ew', pady=(0, 3), ipady=1)
        buttons = tk.Frame(compact_panel, bg=PANEL)
        buttons.grid(row=4, column=0, sticky='ew')
        self.open_button = self.button(buttons, tr('ui_535bc78c9148'), self.launch, True)
        self.open_button.pack(side='left', fill='x', expand=True, padx=(0, 4))
        self.reconnect_button = self.button(buttons, tr('ui_64d04acedf37'), lambda: self.action('/reconnect'))
        self.reconnect_button.pack(side='left', fill='x', expand=True)
        for button in (self.open_button,self.reconnect_button):
            button.sk_symbol='roblox'
        compact_panel.rowconfigure(5, weight=1)
        self.profile_button = self.button(compact_panel, tr('ui_c8e4eed80827'), self.toggle_controls)
        self.profile_button.grid(row=6, column=0, sticky='ew', pady=(4, 3))
        bottom_tools = tk.Frame(compact_panel, bg=PANEL)
        bottom_tools.grid(row=7, column=0, sticky='ew')
        self.button(bottom_tools, tr('ui_eb4d4196e7cc'), self.heartbeat).pack(side='left', fill='x', expand=True, padx=(0, 3))
        tools = tk.Menubutton(bottom_tools, text=tr('ui_55e6a46a7716'), bg='#414141', fg=TEXT, relief='raised', bd=1, padx=6, pady=2, cursor='hand2')
        tools_menu = tk.Menu(tools, tearoff=False, bg=PANEL, fg=TEXT)
        for title, action in ((tr('ui_ac1bfe35e71d'), self.show_search), (tr('ui_e282d008dca7'), self.connection_details), (tr('ui_bea29e92ac2b'), self.history), (tr('ui_7e96f97a3fbf'), self.auth_check), (tr('ui_040835e837a6'), self.diagnostic), ('FPS', self.fps_dialog), (tr('ui_05744e4e7ae0'), self.show_optimization), (tr('ui_cfeb11c07f77'), self.updates), (tr('ui_8366d72b4661'), self.select_all), (tr('ui_6fc2e4220f00'), lambda: self.run('/cancel', {}))):
            tools_menu.add_command(label=display(title), command=action)
        tools_menu.add_separator()
        tools_menu.add_command(label=display(tr('ui_1326845d5435')), command=self.toggle_compact)
        tools_menu.add_checkbutton(label=display(tr('ui_b430235815cd')), variable=self.detail_columns, command=self.set_list_columns)
        self.tools_button = tools
        tools.configure(menu=tools_menu)
        tools.pack(side='left', fill='x', expand=True)
        root.bind('<Control-f>', lambda event: self.show_search())
        self.profile_window = tk.Toplevel(root, bg=PANEL)
        self.bind_open_fade(self.profile_window)
        self.profile_window.withdraw()
        self.profile_window.title(tr('ui_2feea7cfc5eb'))
        self.profile_window.geometry(f'{min(round(420 * scale), area_width - 60)}x{min(round(600 * scale), area_height - 100)}{area_x + 24:+d}{area_y + 24:+d}')
        self.profile_window.transient(root)
        self.profile_window.protocol('WM_DELETE_WINDOW', self.profile_window.withdraw)
        sidebar_shell = tk.Frame(self.profile_window, bg=PANEL)
        sidebar_shell.pack(fill='both', expand=True)
        self.controls_shell = sidebar_shell
        self.controls_visible = False
        canvas = tk.Canvas(sidebar_shell, bg=PANEL, highlightthickness=0)
        scroll = ttk.Scrollbar(sidebar_shell, orient='vertical', command=canvas.yview)
        scroll.pack(side='right', fill='y')
        canvas.pack(side='left', fill='both', expand=True)
        canvas.configure(yscrollcommand=scroll.set)
        sidebar = tk.Frame(canvas, bg=PANEL, padx=10, pady=8)
        item = canvas.create_window((0, 0), window=sidebar, anchor='nw')
        sidebar.bind('<Configure>', lambda e: canvas.configure(scrollregion=canvas.bbox('all')))
        canvas.bind('<Configure>', lambda e: canvas.itemconfigure(item, width=e.width))
        self.label(sidebar, tr('ui_3dc3c8f5a52e'), size=12, bold=True).pack(anchor='w', pady=(0, 8))
        self.label(sidebar, tr('ui_1baf452d8d0f'), wrap=222).pack(anchor='w', pady=(8, 0))
        self.rejoin_delay = self.entry(sidebar)
        self.rejoin_delay.insert(0, str(settings.get('rejoin_delay', 20)))
        self.rejoin_delay.pack(fill='x', ipady=3)
        self.label(sidebar, tr('ui_7b6f5a9f8ef9'), color=MUTED).pack(anchor='w', pady=(8, 0))
        self.max_attempts = self.entry(sidebar)
        self.max_attempts.insert(0, str(settings.get('max_attempts', 3)))
        self.max_attempts.pack(fill='x', ipady=3)
        self.label(sidebar, tr('ui_c5e041e41a35'), color=MUTED, wrap=222).pack(anchor='w', pady=5)
        self.use_profiles = tk.BooleanVar(value=True)
        tk.Checkbutton(sidebar, text=tr('ui_8a058d7e8230'), variable=self.use_profiles, bg=PANEL, fg=TEXT, selectcolor=BG, activebackground=PANEL, activeforeground=TEXT).pack(anchor='w')
        self.dimensions = {}
        for key, label, default in (('limit', tr('ui_d917a6580f1a'), 2), ('width', tr('ui_d5d367932c3a'), 320), ('height', tr('ui_ffc3560fe2d9'), 240)):
            row = tk.Frame(sidebar, bg=PANEL)
            row.pack(fill='x', pady=(6, 0))
            self.label(row, label, color=MUTED).pack(side='left')
            entry = self.entry(row)
            entry.config(width=6)
            entry.insert(0, settings.get(key, default))
            entry.pack(side='right', ipady=3)
            self.dimensions[key] = entry
        self.label(sidebar, tr('ui_4d6ffe40c5f0'), color=MUTED, wrap=222).pack(anchor='w', pady=(8, 0))
        self.profile_fps = self.entry(sidebar)
        self.profile_fps.insert(0, '10')
        self.profile_fps.pack(fill='x', ipady=3)
        for title, action in ((tr('ui_a3b8cef37b6c'), self.save_selected_profile), (tr('ui_486d752a9a9e'), self.connection_details), (tr('ui_6fc2e4220f00'), lambda: self.run('/cancel', {})), (tr('ui_64feb1dcfd4a'), self.rejoin), (tr('ui_6398895fde8a'), lambda: self.action('/pause')), (tr('ui_8366d72b4661'), self.select_all), (tr('ui_b6ae7ef07df1'), self.remove)):
            self.button(sidebar, title, action, title == tr('ui_3ec2c6b05cf8')).pack(fill='x', pady=(4, 0))
        self.rejoin_status = self.label(sidebar, '', color=MUTED, wrap=222)
        self.rejoin_status.pack(anchor='w', pady=(12, 0))
        self.root.after(80, self.drain)
        self.init_workspace()
        from ui_deck import Deck
        self.deck = Deck(self)
        for title, nav in self.sidebar_nav.items():
            self.install_tooltip(nav, title)
        self.startup_update_checked = False
        self.refresh()

    def build_config(self, parent, settings):
        parent.configure(bg=self.palette['bg'])
        parent.grid_rowconfigure(0, weight=1)
        parent.grid_columnconfigure(1, weight=1)
        from sk_settings import window as prefs
        self.preferences_view = None
        sidebar = tk.Frame(parent, bg=self.palette['surface'], width=round(176*self.ui_scale), padx=10, pady=12)
        sidebar.grid(row=0, column=0, sticky='nsew', padx=(0, 1))
        sidebar.grid_propagate(False)
        content = tk.Frame(parent, bg=self.palette['bg'], padx=14, pady=12)
        content.grid(row=0, column=1, sticky='nsew')
        tk.Label(sidebar, text='SK REJOIN', bg=self.palette['surface'], fg=self.palette['accent'],
                 font=('Segoe UI', 9, 'bold'), anchor='w').pack(fill='x', padx=6, pady=(4, 2))
        tk.Label(sidebar, text='Configurações', bg=self.palette['surface'], fg=self.palette['text'],
                 font=('Segoe UI', 14, 'bold'), anchor='w').pack(fill='x', padx=6, pady=(0, 12))

        if prefs.ENABLED:
            sidebar.destroy()
            self.preferences_view = prefs.Preferences(self, parent, content)
            _, _, aw, ah = theme.work_area(self.root)
            self.settings_window.minsize(min(round(760*self.ui_scale), aw-40), min(round(560*self.ui_scale), ah-60))
        style = ttk.Style(self.root)
        style.layout('Settings.TNotebook.Tab', [])
        style.configure('Settings.TNotebook', background=self.palette['bg'], borderwidth=0,
                        bordercolor=self.palette['bg'], lightcolor=self.palette['bg'], darkcolor=self.palette['bg'])
        options = ttk.Notebook(content, style='Settings.TNotebook')
        self.config_sections = options

        self.config_page_scroll = []

        def scroll_page(title):
            shell = tk.Frame(options, bg=BG)
            options.add(shell, text=title)
            canvas = tk.Canvas(shell, bg=BG, highlightthickness=0)
            scrollbar = ttk.Scrollbar(shell, orient='vertical', command=canvas.yview)
            canvas.pack(side='left', fill='both', expand=True)
            body = tk.Frame(canvas, bg=BG)
            item = canvas.create_window((0, 0), window=body, anchor='nw')

            def update_scroll_region(_event=None):
                bounds = canvas.bbox(item)
                if not bounds:
                    return
                viewport = max(1, canvas.winfo_height())
                content_height = bounds[3] - bounds[1]
                has_overflow = content_height > viewport + 1
                if has_overflow:
                    if not scrollbar.winfo_manager():
                        scrollbar.pack(side='right', fill='y')
                    canvas.configure(scrollregion=bounds, yscrollcommand=scrollbar.set)
                else:
                    canvas.yview_moveto(0)
                    canvas.configure(scrollregion=(bounds[0], bounds[1], bounds[2], max(bounds[3], bounds[1] + viewport)), yscrollcommand='')
                    if scrollbar.winfo_manager():
                        scrollbar.pack_forget()

            def resize_body(event):
                canvas.itemconfigure(item, width=max(1, event.width))
                canvas.after_idle(update_scroll_region)

            def scroll_page_wheel(event):
                if canvas.yview() != (0.0, 1.0):
                    canvas.yview_scroll(-int(event.delta / 120), 'units')
                return 'break'

            body.bind('<Configure>', update_scroll_region)
            canvas.bind('<Configure>', resize_body)
            canvas.bind('<MouseWheel>', scroll_page_wheel)
            body.bind('<MouseWheel>', scroll_page_wheel)
            self.config_page_scroll.append((shell, canvas, scrollbar))
            return body
        general = scroll_page(tr('ui_b6748d4ef8da'))
        roblox = scroll_page('Roblox')
        appearance = scroll_page(tr('ui_8ecb9f1828bd'))
        advanced = scroll_page(tr('ui_e0e8ba9a498d'))
        self.general_page,self.appearance_page,self.advanced_page=general,appearance,advanced
        self.build_ui_sections(general, general, appearance, advanced)
        self.build_discord_settings(advanced)
        if not self.preferences_view:
            title_row = tk.Frame(content, bg=self.palette['bg'])
            title_row.pack(fill='x', pady=(0, 8))
            heading = tk.Frame(title_row, bg=self.palette['bg'])
            heading.pack(side='left', fill='x', expand=True)
            self.label(heading, 'Preferências do aplicativo', size=15, bold=True).pack(anchor='w')
            self.label(heading, 'Ajuste a aparência e o comportamento.', size=8, color=self.palette['muted']).pack(anchor='w', pady=(1, 0))
            search_bar = tk.Frame(title_row, bg=self.palette['surface'], padx=8, pady=4,
                                  highlightthickness=1, highlightbackground=self.palette['border'])
            search_bar.pack(side='right', padx=(10, 0))
            tk.Label(search_bar, text='⌕', bg=self.palette['surface'], fg=self.palette['muted'], font=('Segoe UI', 11)).pack(side='left', padx=(0, 4))
            search = tk.StringVar()
            search_entry = self.entry(search_bar)
            search_entry.config(textvariable=search)
            search_entry.configure(width=22, relief='flat', bd=0, highlightthickness=0, bg=self.palette['surface'])
            search_entry.pack(side='left')
            search.trace_add('write', lambda *args: self.find_setting(search.get()))
        options.pack(fill='both', expand=True)
        if not self.preferences_view:
            section_specs = [
                ('⌂', tr('ui_b6748d4ef8da'), general),
                ('♧', 'Roblox', roblox),
                ('◐', tr('ui_8ecb9f1828bd'), appearance),
                ('⋯', tr('ui_e0e8ba9a498d'), advanced),
            ]
            self.config_nav_buttons = []
            for index, (icon, label, _page) in enumerate(section_specs):
                button = self.settings_button(sidebar, f'{icon}  {display(label)}',
                                               lambda i=index: self.select_config_section(i), nav=True)
                button.pack(fill='x', pady=3)
                if _page is roblox:button.sk_symbol='roblox'
                self.config_nav_buttons.append(button)
        options.bind('<<NotebookTabChanged>>', lambda _event: (self.refresh_config_nav(), self.reset_config_scroll()), add='+')
        # Keep the existing utility available outside the settings notebook.
        performance = self.optimization_window = tk.Toplevel(self.root)
        self.bind_open_fade(performance)
        performance.withdraw()
        performance.title(tr('ui_05744e4e7ae0'))
        performance.transient(self.root)
        performance.protocol('WM_DELETE_WINDOW',performance.withdraw)
        panel = tk.Frame(performance, bg=PANEL, padx=20, pady=16)
        panel.pack(fill='x', padx=18, pady=12)
        self.label(panel, tr('ui_2ef676178ad2'), size=15, bold=True).pack(anchor='w')
        self.label(panel, tr('ui_cc3326844f82'), color=MUTED, wrap=650).pack(anchor='w', pady=8)
        self.opt_folder = self.entry(panel)
        self.opt_folder.insert(0, settings.get('optimizationFolder', ''))
        self.opt_folder.pack(fill='x', pady=4)
        self.settings_button(panel, tr('ui_b03525362de6'), self.choose_optimization_folder).pack(anchor='w')
        self.label(panel, tr('ui_3b2b652148d5'), color=MUTED, wrap=650).pack(anchor='w', pady=5)
        line = tk.Frame(panel, bg=PANEL)
        line.pack(fill='x', pady=8)
        self.label(line, tr('ui_9a5f27733594')).pack(side='left', padx=(0, 8))
        self.opt_fps = self.entry(line)
        self.opt_fps.config(width=5)
        self.opt_fps.insert(0, '10')
        self.opt_fps.pack(side='left', padx=(0, 12))
        self.settings_button(line, 'OTIMIZAR', lambda: self.optimize('apply'), True).pack(side='left', padx=(0, 8))
        self.settings_button(line, tr('ui_e65c9e38cd7f'), lambda: self.optimize('restore')).pack(side='left')
        self.opt_status = self.label(panel, tr('ui_506d9453649e'), wrap=650)
        self.opt_status.pack(anchor='w')
        if self.preferences_view:
            fps_parent = prefs.section(self, roblox, 'Limite de FPS global', 'sliders')
            roblox = prefs.section(self, roblox, 'Múltiplas instâncias', 'roblox')
        else:
            fps_parent = roblox
        self.fps_host=tk.Frame(fps_parent,bg=PANEL,padx=20,pady=14)
        if self.preferences_view:
            self.fps_host.configure(padx=0, pady=0)
        else:
            self.fps_host.pack(fill='x',padx=18,pady=(0,12))
        if self.preferences_view:
            fps_parent.master.pack_forget()
        block = tk.Frame(roblox, bg=PANEL, padx=20, pady=16)
        block.pack(fill='x', padx=18, pady=(0, 12))
        self.label(block, tr('ui_ead8eeb4740e'), size=15, bold=True).pack(anchor='w')
        self.block_acc = tk.BooleanVar(value=settings.get('blockACC') is True)
        prefs.switch(self, block, text=tr('ui_4ecd11d82066'), variable=self.block_acc, command=self.save_block_acc, bg=PANEL, fg=TEXT, selectcolor=BG, activebackground=PANEL, activeforeground=TEXT).pack(fill='x', anchor='w', pady=8)
        self.label(block, tr('ui_d24e94249bee'), color=MUTED, wrap=650).pack(anchor='w')
        box = tk.Frame(roblox, bg=PANEL, padx=20, pady=18)
        box.pack(fill='x', padx=22, pady=15)
        self.label(box, tr('ui_1b933a4ac4ce'), size=16, bold=True).pack(anchor='w')
        self.config_multi = self.label(box, tr('ui_2c2c1c5e3323'), color=MINT, wrap=850)
        self.config_multi.pack(anchor='w', pady=8)
        self.label(box, tr('ui_2b470c6caaf2'), color=MUTED, wrap=850).pack(anchor='w')
        for name, page in [(tr('ui_b6748d4ef8da'), general), (tr('ui_fe22d91274fc'), performance), (tr('ui_8ecb9f1828bd'), appearance)]:
            self.settings_button(page, tr('ui_fb9e88ee4bdb'), lambda n=name: self.reset_section(n)).pack(anchor='w', padx=16, pady=12)

    def select_config_section(self, index):
        self.config_sections.select(index)
        self.refresh_config_nav()
        self.reset_config_scroll()

    def reset_config_scroll(self):
        if not hasattr(self, 'config_page_scroll') or not hasattr(self, 'config_sections'):
            return
        try:
            current = self.root.nametowidget(self.config_sections.select())
        except (KeyError, tk.TclError):
            return
        for page, canvas, _scrollbar in self.config_page_scroll:
            if page == current:
                canvas.yview_moveto(0)
                return

    def refresh_config_nav(self):
        if not hasattr(self, 'config_nav_buttons') or not hasattr(self, 'config_sections'):
            return
        current = self.config_sections.index('current')
        if self.preferences_view:
            self.preferences_view.refresh(current)
            return
        for index, button in enumerate(self.config_nav_buttons):
            button.set_palette(self.palette, active=index == current)

    def show_optimization(self):
        self.optimization_window.deiconify()
        self.optimization_window.lift()

    def choose_optimization_folder(self):
        folder = filedialog.askdirectory(parent=self.root, title=tr('ui_1f8e83c8058b'))
        if folder:
            self.opt_folder.delete(0, 'end')
            self.opt_folder.insert(0, folder)

    def optimize(self, action):
        try:
            fps = int(self.opt_fps.get()) if action == 'apply' else 10
        except ValueError:
            self.opt_status.config(text=tr('ui_6f1c30f3a70b'))
            return

        def done(result):
            self.opt_status.config(text=result['message'])
            self.economy = action == 'apply'
            if self.compact != self.economy:
                self.toggle_compact()
        self.run('/optimization', {'action': action, 'fps': fps, 'folder': self.opt_folder.get().strip()}, done)

    def save_block_acc(self):
        desired = self.block_acc.get()

        def done(value, error):
            self.pending = False
            if error:
                self.block_acc.set(not desired)
            self.notice.config(text=error or (tr('ui_8f59149b6e77') if value['enabled'] else tr('ui_a70f2c616442')))
        if self.pending:
            self.block_acc.set(not desired)
            return
        self.pending = True
        self.dispatch('/block-acc', {'enabled': desired}, done)

    def bootstrap_action(self, action, path=None):

        def done(value):
            available = value.get('available')
            text = tr('ui_7efc400a3ae0') + value.get('version', '') if value.get('installed') else tr('ui_8778bde24c9c')
            if available:
                text += tr('ui_cb230978adc9') + available['version']
            if value.get('path'):
                text += '\n' + value['path']
            if action == 'download':
                text += tr('ui_4dd55c612c5a')
            elif action == 'open':
                text += tr('ui_6006c83d3ec4')
            self.bootstrap_status.config(text=text)
        self.run('/bootstrapper', {'action': action, 'path': path}, done)

    def choose_bootstrapper(self):
        path = filedialog.askopenfilename(parent=self.root, title=tr('ui_1478327672a1'), filetypes=[(tr('ui_9e0da1d60e25'), '*.exe')])
        if path:
            self.bootstrap_action('select', path)

    def label(self, parent, text, size=10, color=TEXT, bold=False, wrap=0):
        label = tk.Label(parent, text=text, bg=parent.cget('bg'), fg=color, anchor='w', justify='left', wraplength=wrap, font=('Segoe UI', min(size, 14), 'bold' if bold else 'normal'))
        if wrap and getattr(self, 'preferences_view', None) and parent.winfo_toplevel() is self.settings_window:
            def fit(event):
                available = max(120, event.width - 2*int(parent.cget('padx')) - 38)
                label.configure(wraplength=min(available, wrap))
            parent.bind('<Configure>', fit, add='+')
        return label

    def button(self, parent, text, action, primary=False):
        is_primary = (primary and text == tr('ui_535bc78c9148')) or text == tr('ui_b96eb457a37b')
        button = self.rounded_button(parent, text, action, primary=is_primary)
        button._sk_primary = is_primary
        button._sk_role = 'primary' if button._sk_primary else 'discreet' if text in (tr('ui_6dd94e23a8f9'), tr('ui_871f24c4cdaf')) else 'secondary'
        if hasattr(self, 'palette'):
            self.install_tooltip(button, lambda b=button: getattr(b, '_sk_reason', '') or b.cget('text') if str(b.cget('state')) == 'disabled' else '')
        return button

    def entry(self, parent):
        return tk.Entry(parent, bg='#202020', fg=TEXT, insertbackground=MINT, relief='flat', bd=0, highlightthickness=1, highlightbackground=LINE, highlightcolor=MINT, selectbackground='#3b587b')

    def dialog(self, title):
        window = tk.Toplevel(self.root, bg=PANEL)
        self.bind_open_fade(window)
        window.bind('<Destroy>', lambda event: self._temporary_dialog_closed() if event.widget is window else None, add='+')
        window.title(display(title))
        scale = getattr(self, 'ui_scale', 1.0)
        available_x, available_y, available_width, available_height = theme.work_area(self.root)
        window.geometry(f'{min(round(660 * scale), available_width - 80)}x{min(round(520 * scale), available_height - 100)}{available_x + 30:+d}{available_y + 30:+d}')
        window.minsize(530, 320)
        window.transient(self.root)
        canvas = tk.Canvas(window, bg=PANEL, highlightthickness=0)
        scroll = ttk.Scrollbar(window, orient='vertical', command=canvas.yview)
        scroll.pack(side='right', fill='y')
        canvas.pack(side='left', fill='both', expand=True)
        canvas.configure(yscrollcommand=scroll.set)
        body = tk.Frame(canvas, bg=PANEL, padx=24, pady=22)
        item = canvas.create_window((0, 0), window=body, anchor='nw')
        body.bind('<Configure>', lambda event: canvas.configure(scrollregion=canvas.bbox('all')))
        canvas.bind('<Configure>', lambda event: canvas.itemconfigure(item, width=event.width))
        self.label(body, title, size=17, bold=True).pack(anchor='w', pady=(0, 10))
        if hasattr(self, 'palette'):
            self.root.after_idle(lambda: theme.apply(self.root, self.palette, getattr(self, 'ui_scale', 1.0)))
        return body

    def request(self, path, data):
        request = Request(f'http://127.0.0.1:{self.port}{path}', data=json.dumps(data).encode(), headers={'Content-Type': 'application/json', 'X-Rejoin-Key': self.key})
        try:
            with build_opener(ProxyHandler({})).open(request, timeout=1600 if path in ('/import', '/install', '/bootstrapper') else 45) as response:
                return json.load(response)
        except HTTPError as error:
            raise ValueError(json.load(error)['error']) from None

    def dispatch(self, path, data, callback):

        def worker():
            try:
                result = self.request(path, data)
                self.events.put((callback, result, None))
            except Exception as error:
                self.events.put((callback, None, str(error)))
        Thread(target=worker, daemon=True).start()

    def drain(self):
        try:
            while True:
                callback, value, error = self.events.get_nowait()
                callback(value, error)
        except Empty:
            pass
        finally:
            self.root.after(80, self.drain)

    def run(self, path, data, done=None):
        if self.pending:
            self.notice.config(text=tr('ui_44b13386cdc7'))
            return
        self.pending = True
        if hasattr(self, 'palette'):
            self.validate_destination()
        self.notice.config(text=tr('ui_53acce39d40f'))

        def finished(value, error):
            self.pending = False
            if hasattr(self, 'palette'):
                self.validate_destination()
            self.notice.config(text=error or tr('ui_ed9ff3e79c5f'))
            if not error and done:
                done(value)
        self.dispatch(path, data, finished)

    def refresh(self):
        self.dispatch('/state', {}, self.refresh_done)

    def refresh_done(self, state, error):
        if error and hasattr(self,'dashboard'):self.dashboard.received(True)
        if error:
            self.notice.config(text=error)
        else:
            self.state = state
            if hasattr(self,'hb') and self.hb.c['new']:
                previous=getattr(self,'hb_destinations',{})
                current={}
                for item in state['accounts']:
                    key=item['userId']
                    if item.get('place') and recent(item):
                        current[key]=item['place']
                changes=[v for k,v in current.items() if k in previous and previous[k]!=v]
                self.hb_destinations={**previous,**current}
                if changes:
                    saved=self.ui_prefs.get('destinations',[])
                    self.ui_prefs['destinations']=list(dict.fromkeys(changes[::-1]+saved))[:8]
                    self.persist_ui()
            if state.get('vaultNotice'):
                self.notice.config(text=state['vaultNotice'])
            elif state.get('dataNotice'):
                self.notice.config(text=state['dataNotice'])
            rows = {str(row['userId']): row for row in state['accounts']}
            h=getattr(self,'features',None)
            if h:h.observed(rows)
            cache = getattr(self, 'row_cache', {})
            next_cache = {}
            for identity in self.rows.keys() - rows.keys():
                self.table.delete(identity)
            for index, (identity, row) in enumerate(rows.items()):
                values = (row['username'], self.connection_text(row), '—' if row['age'] is None else tr('ui_54fbd60b2373', p0=row['age']), '—' if row.get('connected') is None else tr('ui_f4587e3c182e', p0=row['connected'] // 60), tr('ui_144ffd9ba321') if not row.get('rejoin') else f"{row['attempts']}/{row['maxAttempts']}" + (tr('ui_1d3f55212ba6') if row['attempts'] >= row['maxAttempts'] else tr('ui_57c5ab791359') if row.get('nextIn') is None else tr('ui_c08d02286152', p0=row['nextIn'])), row.get('jobId', '')[:8] or (tr('ui_8f5e025aa2f8') if state.get('blockACC') and row['age'] is not None else '—'))
                if h:
                    alias=h.data['notes'].get(identity,{}).get('alias','') if h.on('notes') else ''
                    values=(h.name(row)+(' · '+alias if alias else ''),h.text(values[1]),*values[2:-1],h.identifier(values[-1]))
                tags = ('even' if index % 2 == 0 else 'odd', semantic_state(row))
                next_cache[identity] = (values, tags)
                if identity in self.rows:
                    if cache.get(identity) != (values, tags):
                        self.table.item(identity, values=values, tags=tags)
                else:
                    self.table.insert('', 'end', iid=identity, values=values, tags=tags)
            self.row_cache = next_cache
            if getattr(self, 'icons', None):
                mode = self.theme_choice.get()
                if mode == 'custom': mode = 'violet'
                if mode not in ('classic','violet','blue','mint','pink','black','white'): mode = 'violet'
                for identity, row in rows.items():
                    if cache.get(identity) != next_cache.get(identity):
                        icon = self.icons.get((mode, self.icon_key(row)))
                        if icon:
                            self.table.item(identity, image=icon)
            self.rows = rows
            if hasattr(self,'dashboard'):self.dashboard.received(False)
            if h and hasattr(h,'account_tools'):h.account_tools.observe(rows)
            if hasattr(self,'deck'):
                self.deck.sample()
            if hasattr(self, 'search'):
                self.filter_accounts()
            for label, value in zip(self.metrics, (len(rows), sum((recent(r) for r in rows.values())), sum(self.row_has_error(row) for row in rows.values()))):
                label.config(text=value)
            if hasattr(self, 'empty'):
                if rows:
                    self.empty.place_forget()
                else:
                    self.empty.place(relx=0.5, rely=0.5, anchor='center')
            if hasattr(self, 'startup_update_checked') and (not self.startup_update_checked) and state.get('repo'):
                self.startup_update_checked = True
                self.check_startup_update(state['repo'])
            self.config_multi.config(text=state['multi'])
            if hasattr(self, 'version_chip'):
                self.version_chip.config(text=tr('ui_1ae9cb3d7148') + state['version'])
            if hasattr(self, 'startup_progress'):
                self.startup_progress.config(text=state.get('startupStatus', ''))
            if hasattr(self, 'footer_selection'):
                errors = sum((self.row_has_error(row) for row in rows.values()))
                self.footer_selection.config(text=tr('ui_df71a54f3933', p0=len(self.ids()), p1=errors))
            self.rejoin_status.config(text=tr('ui_9de78c0ac341', p0=state['rejoin'], p1=state['multi'], p2=state.get('appVisibility', '') + ' · ' + state.get('startupStatus', ''), p3=state['version']))
        self.render_refinement()
        self.root.after(4000 if self.economy else 2000, self.refresh)

    def show_config(self):
        self.settings_window.deiconify()
        self.settings_window.lift()
        self.root.after_idle(self.reset_config_scroll)
        self.root.after(800, self.refresh_discord_status)

    def build_discord_settings(self, parent):
        import discord_control
        from sk_settings.window import section, switch
        if self.preferences_view:
            parent = section(self, parent, 'Painel do Discord', 'discord')
            parent.master.pack_configure(before=self.advanced_page.pack_slaves()[0])
        panel = tk.Frame(parent, bg=PANEL, padx=16, pady=12)
        if self.preferences_view:
            panel.pack(fill='x')
            panel.configure(padx=2, pady=0)
        else:
            children = parent.winfo_children()
            panel.pack(fill='x', padx=14, pady=10, before=children[0] if children else None)
            self.label(panel, 'Painel do Discord', size=14, bold=True).pack(anchor='w')
        self.label(panel, 'Controle este PC pelo Discord. O app precisa estar aberto ou minimizado na bandeja. Informe um canal para publicar um painel com botões persistentes.',
                   color=MUTED, wrap=600).pack(anchor='w', pady=(3, 8))
        try:
            config = discord_control.load_config()
        except (ValueError, OSError):
            config = {'enabled': False, 'guild_id': '', 'user_id': '', 'channel_id': ''}
        self.discord_enabled = tk.BooleanVar(value=config.get('enabled', False))
        switch(self, panel, text='Ativar bot do Discord', variable=self.discord_enabled,
                       bg=PANEL, fg=TEXT, selectcolor=BG, activebackground=PANEL,
                       activeforeground=TEXT).pack(fill='x', anchor='w', pady=(0, 5))
        fields = (
            ('Token do bot (vazio mantém o salvo)', 'token', True),
            ('ID do servidor Discord', 'guild_id', False),
            ('Seu ID de usuário Discord autorizado', 'user_id', False),
            ('ID do canal para publicar o painel (opcional)', 'channel_id', False),
            ('Webhook para cartão de status e avisos (opcional)', 'webhook_url', True),
        )
        self.discord_fields = {}
        for title, key, secret in fields:
            self.label(panel, title, color=MUTED).pack(anchor='w', pady=(5, 1))
            field = self.entry(panel)
            if secret:
                field.configure(show='•')
            if key == 'guild_id':
                field.insert(0, config.get('guild_id', ''))
            elif key == 'user_id':
                field.insert(0, config.get('user_id', ''))
            elif key == 'channel_id':
                field.insert(0, config.get('channel_id', ''))
            field.pack(fill='x', ipady=5 if self.preferences_view else 0)
            self.discord_fields[key] = field
        self.discord_status_label = self.label(panel, 'Desconectado', color=MUTED, wrap=600)
        self.discord_status_label.pack(anchor='w', pady=(8, 4))
        self.discord_clear_webhook = tk.BooleanVar(value=False)
        switch(self, panel, text='Remover webhook salvo', variable=self.discord_clear_webhook,
                       bg=PANEL, fg=TEXT, selectcolor=BG, activebackground=PANEL,
                       activeforeground=TEXT).pack(fill='x', anchor='w', pady=(0, 4))
        self.button(panel, 'Salvar e conectar', self.save_discord_settings, True).pack(anchor='w', pady=(2, 0))

    def save_discord_settings(self):
        payload = {key: field.get().strip() for key, field in self.discord_fields.items()}
        payload['enabled'] = bool(self.discord_enabled.get())
        payload['clear_webhook'] = bool(self.discord_clear_webhook.get())

        def saved(value):
            self.discord_status_label.config(text=value.get('status', 'Salvo.'))
            self.discord_clear_webhook.set(False)
            self.mark_config_clean()
            self.root.after(1200, self.refresh_discord_status)
        self.run('/discord/config', payload, saved)

    def refresh_discord_status(self):
        if (not self.discord_status_label.winfo_exists()
                or self.settings_window.state() == 'withdrawn'):
            return

        def updated(value, error):
            if self.discord_status_label.winfo_exists():
                self.discord_status_label.config(text=error or value.get('status', 'Desconectado'))
            self.root.after(3000, self.refresh_discord_status)
        self.dispatch('/discord/status', {}, updated)

    def _temporary_dialog_closed(self):
        callback = getattr(self, 'on_temporary_dialog_closed', None)
        if callback:
            callback()

    def show_search(self):
        if getattr(self,'dashboard',None) and self.dashboard.active:return self.dashboard.search()
        if not self.filters_frame.winfo_manager():
            if self.theme_choice.get() == 'classic':
                self.filters_frame.pack(fill='x', pady=(0, 3), after=self.accounts_heading)
            else:
                self.filters_frame.pack(before=self.table.master, fill='x', pady=(0, 3))
        self.search_field.focus_set()

    def toggle_controls(self):
        self.controls_visible = True
        self.profile_window.deiconify()
        self.profile_window.lift()

    @staticmethod
    def connection_text(row):
        return status_text(row)

    def filter_accounts(self):
        query = self.search.get().strip().casefold()
        category = self.state_filter.get()
        tools=getattr(getattr(self,'features',None),'account_tools',None)
        terms=[]
        if tools:
            from features.account_tools import matches as match_filters
            query,terms=tools.query(query)
        dashboard=getattr(self,'dashboard',None)
        nova_filter=None
        if dashboard and dashboard.active:
            from ui_nova import state as dashboard_state
            nova_filter={1:'online',2:'loading',4:'error',6:'offline'}.get(self.deck.chooser.current())
        visible = 0
        for identity, row in self.row_order() if hasattr(self, 'sort_column') else self.rows.items():
            fresh = recent(row)
            match = query in (row.get('username', '') + ' ' + identity).casefold()
            h=getattr(self,'features',None)
            if h:
                if h.on('notes'):
                    from features.notes import matches
                    match=match or matches(h.data['notes'].get(identity,{}),query)
                if h.on('groups') and h.active_group!='*':
                    match=match and h.data['members'].get(identity,'')==h.active_group
            if terms:
                match=match and match_filters(terms,identity,row,h.data,self.ui_prefs.get('favoritesV1',[]))
            if nova_filter:match=match and dashboard_state(row)==nova_filter
            else:match = match and ((category == 'Desconectadas' and row.get('status') == 'Desconectada') or category == tr('ui_8a3c3440366a') or (category == tr('ui_0c661608c587') and fresh and (row.get('connection') == tr('ui_ef40dbe45178'))) or (category == tr('ui_b419880b4c70') and semantic_state(row)=='loading') or (category == tr('ui_09763d9fa8a7') and (not fresh)) or (category == tr('ui_0748e2f5bdcf') and self.row_has_error(row)) or (category == tr('ui_ead8eeb4740e') and row.get('status', '').startswith(tr('ui_ead8eeb4740e'))))
            if getattr(getattr(self, 'deck', None), 'favorite_filter', False):
                match = match and identity in self.ui_prefs.get('favoritesV1', [])
            if match:
                if identity not in self.table.get_children() or self.table.index(identity) != visible:
                    self.table.move(identity, '', visible)
                visible += 1
            else:
                self.table.selection_remove(identity)
                self.table.detach(identity)
        self.search_hint.config(text=tr('ui_35f8518f4786', p0=visible, p1=len(self.rows)))
        self.selection_info.config(text=tr('ui_4a62e217880b', p0=len(self.table.selection())))

        if hasattr(self,'deck'): self.deck.update()
        if getattr(self,'refined',False):self.schedule_fit()

    def account_selected(self, event=None):
        self.update_footer()
        if hasattr(self, 'palette'):
            self.root.after_idle(self.validate_destination)
        self.load_profile(event)
        ids = self.ids()
        if len(ids) == 1:
            row = self.rows.get(str(ids[0]), {})
            self.current_account.config(text=row.get('username', '') + tr('ui_ffe2f9374a97') + str(ids[0]))
            self.compact_status.config(text=self.connection_text(row))
        else:
            self.current_account.config(text=tr('ui_f5cfd70fef54', p0=len(ids)))
            self.compact_status.config(text=tr('ui_4466995d575f'))
        self.selection_info.config(text=tr('ui_4a62e217880b', p0=len(self.ids())))
        if len(self.ids()) == 1:
            row = self.rows.get(str(self.ids()[0]), {})
            self.selected_summary.config(text=row.get('username', '') + '  /  ' + self.connection_text(row))
        else:
            self.selected_summary.config(text=tr('ui_49a688b3c2ca', p0=len(self.ids())))

        self.render_refinement()
        if hasattr(self,'features'):
            self.features.selected()
            if self.features.hidden_data:
                self.selected_summary.config(text=self.features.text(self.selected_summary.cget('text')))
        if hasattr(self,'deck'): self.deck.update()

    def select_all(self):
        self.table.selection_set(self.table.get_children())

    def ids(self):
        return [int(identity) for identity in self.table.selection()]

    def action(self, path, targets=None):
        try:
            place = int(self.place.get().strip())
        except ValueError:
            self.notice.config(text=tr('ui_56087a9cfb50'))
            return
        ids = self.ids() if targets is None else targets
        if not ids:
            self.notice.config(text=tr('ui_0890e3632aa9'))
            return
        payload = {'ids': ids, 'place': place, 'use_profiles': self.use_profiles.get()}
        if path in ('/rejoin', '/pause'):
            payload['disable'] = path == '/pause'
            path = '/rejoin'
            try:
                payload['rejoin_delay'] = int(self.rejoin_delay.get().strip())
                payload['max_attempts'] = int(self.max_attempts.get().strip())
            except ValueError:
                self.notice.config(text=tr('ui_76206e422165'))
                return
        if path in ('/launch', '/reconnect'):
            try:
                payload.update({key: int(field.get()) for key, field in self.dimensions.items()})
            except ValueError:
                self.notice.config(text=tr('ui_844eff263459'))
                return
        if path in ('/launch', '/reconnect') and hasattr(self, 'ui_prefs'):
            recent = self.ui_prefs.get('destinations', [])
            self.ui_prefs['destinations'] = [place] + [p for p in recent if p != place][:7]
            self.render_refinement()
            self.persist_ui()
        self.run(path, payload)

    def build_startup(self, host, settings):
        panel = tk.Frame(host, bg=PANEL, padx=20, pady=18)
        panel.pack(fill='x', padx=18, pady=12)
        self.label(panel, tr('ui_89a60d625693'), size=16, bold=True).pack(anchor='w')
        self.start_windows = tk.BooleanVar(value=bool(settings.get('startWithWindows')))
        self.companion_enabled = tk.BooleanVar(value=bool(settings.get('companionEnabled')))
        self.start_weblauncher = tk.BooleanVar(value=bool(settings.get('startupWebLauncher', True)))
        self.start_accounts = tk.BooleanVar(value=bool(settings.get('startupAccounts')))
        self.startup_ids = list(settings.get('startupAccountIds', []))
        for text, variable in ((tr('ui_2f91d767d3e6'), self.start_windows), (tr('ui_c36d65fd5d82'), self.start_weblauncher), (tr('ui_bc5afc8b32ce'), self.companion_enabled), (tr('ui_00b8d687046f'), self.start_accounts)):
            tk.Checkbutton(panel, text=text, variable=variable, bg=PANEL, fg=TEXT, selectcolor=BG, activebackground=PANEL, activeforeground=TEXT).pack(anchor='w', pady=8)
        self.companion_path = self.entry(panel)
        self.companion_path.insert(0, settings.get('companionPath', ''))
        self.companion_path.pack(fill='x', pady=6)
        self.settings_button(panel, tr('ui_250edc96c87d'), self.choose_companion).pack(anchor='w', pady=5)
        self.start_delays = {}
        for key, text, default in (('webLauncherDelay', tr('ui_f251b73e8f5a'), 10), ('executorDelay', tr('ui_3b29c4b2bad0'), 20)):
            self.label(panel, text, color=MUTED).pack(anchor='w', pady=(8, 2))
            field = self.entry(panel)
            field.insert(0, str(settings.get(key, default)))
            field.pack(anchor='w')
            self.start_delays[key] = field
        self.startup_count = self.label(panel, str(len(self.startup_ids)) + tr('ui_1d7f85059339'), color=MINT)
        self.startup_count.pack(anchor='w', pady=8)
        self.settings_button(panel, tr('ui_48d7ec3aa0ab'), self.set_startup_accounts).pack(anchor='w', pady=5)
        self.label(panel, tr('ui_3bba9dac0f57'), color=MUTED, wrap=700).pack(anchor='w', pady=8)
        self.settings_button(panel, tr('ui_b45329a293e6'), self.save_startup, True).pack(anchor='w', pady=5)
        self.settings_button(panel, tr('ui_198458609e19'), lambda: self.run('/startup', {'action': 'sequence'})).pack(anchor='w', pady=5)
        self.settings_button(panel, tr('ui_06b00a36df2b'), lambda: self.run('/startup', {'action': 'cancel'})).pack(anchor='w', pady=5)
        self.settings_button(panel, tr('ui_f54e062a61af'), lambda: self.run('/startup', {'action': 'open'}, lambda v: self.notice.config(text=v['message']))).pack(anchor='w', pady=5)
        self.label(panel, tr('ui_988d4c3a3378'), color=MUTED, wrap=700).pack(anchor='w', pady=10)
        self.startup_progress = self.label(panel, '', color=MINT, wrap=650)
        self.startup_progress.pack(anchor='w', pady=8)

    def choose_companion(self):
        path = filedialog.askopenfilename(parent=self.root, title=tr('ui_556e79fb4477'), filetypes=[(tr('ui_5590a11391bb'), '*.exe')])
        if path:
            self.companion_path.delete(0, 'end')
            self.companion_path.insert(0, path)

    def set_startup_accounts(self):
        self.startup_ids = self.ids()
        self.startup_count.config(text=str(len(self.startup_ids)) + tr('ui_0a7eb114a947'))

    def save_startup(self):
        try:
            delays = {key: int(field.get()) for key, field in self.start_delays.items()}
        except ValueError:
            self.notice.config(text=tr('ui_bdc05541c4d8'))
            return
        self.run('/startup', {'startWithWindows': self.start_windows.get(), 'companionEnabled': self.companion_enabled.get(), 'companionPath': self.companion_path.get().strip(), 'startupWebLauncher': self.start_weblauncher.get(), 'startupAccounts': self.start_accounts.get(), 'startupAccountIds': self.startup_ids, **delays}, lambda v: (self.mark_config_clean(), self.notice.config(text=v['message'])))

    def save_selected_profile(self):
        try:
            payload = {'ids': self.ids(), 'place': int(self.place.get()), 'delay': int(self.rejoin_delay.get()), 'max_attempts': int(self.max_attempts.get()), 'fps': int(self.profile_fps.get())}
            payload.update({k: int(self.dimensions[k].get()) for k in ('width', 'height')})
        except ValueError:
            self.notice.config(text=tr('ui_153decdffe9a'))
            return
        self.run('/profile', payload, lambda v: (setattr(self, 'profile_dirty', False), self.notice.config(text=v['message'])))

    def connection_details(self):
        selected = [self.rows.get(str(i), {}) for i in self.ids()]
        if not selected:
            self.notice.config(text=tr('ui_641487889457'))
            return
        body = self.dialog(tr('ui_c06aa16165bb'))
        text = tk.Text(body, bg=BG, fg=TEXT, width=75, height=22, wrap='word')
        text.pack(fill='both', expand=True)
        if hasattr(self,'features') and self.features.hidden_data:
            selected=[{**r,'username':self.features.name(r),'jobId':self.features.identifier(r.get('jobId','')),'block':{},'status':self.features.text(r.get('status',''))} for r in selected]
        for row in selected:
            diag = row.get('block', {})
            other = self.rows.get(str(diag.get('conflictUserId')), {}).get('username', '—')
            text.insert('end', tr('ui_e099b420402e', p0=row.get('username'), p1=row.get('connection', '—'), p2=row.get('status'), p3=row.get('jobId') or tr('ui_0cd27ebeee66'), p4=other, p5=diag.get('target') or tr('ui_1172562d2a15'), p6=diag.get('nextIn', 0), p7='suportado' if row.get('fpsSupported') else tr('ui_9d7f5331fc66')))
        text.config(state='disabled')

    def toggle_compact(self):
        self.compact = not self.compact
        if hasattr(self, 'banner') and self.compact and (not self.removal_timer):
            self.banner.pack_forget()
        if hasattr(self, 'ui_prefs'):
            self.ui_prefs['compact'] = self.compact
            self.persist_ui()
        ttk.Style(self.root).configure(tr('ui_d78dca84fb22'), rowheight=20 if self.compact else 28)

    def set_list_columns(self):
        self.table.configure(displaycolumns=('account', 'status', 'age', 'connected', 'retry', 'server') if self.detail_columns.get() else ('account', 'status', 'age'))

    def copy_account(self, field):
        text = '\n'.join((str(self.rows.get(str(identity), {}).get(field, identity if field == 'userId' else '')) for identity in self.ids()))
        if text:
            self.root.clipboard_clear()
            self.root.clipboard_append(text)
            if hasattr(self,'features') and self.features.hidden_data:self.notice.config(text='Copiado (oculto na tela)')

    def export_account(self, mode='cookie'):
        from session_export_ui import show_export
        return show_export(self, mode)

    def account_context(self, event, identity=None):
        identity = identity or self.table.identify_row(event.y)
        if identity and identity not in self.table.selection():
            self.table.selection_set(identity)
        menu = tk.Menu(self.root, tearoff=False, bg=PANEL, fg=TEXT)
        h=getattr(self,'features',None)
        if h and h.on('groups'):menu.add_command(label='Grupos • atribuir seleção',command=h.groups)
        if h and h.on('notes') and identity:menu.add_command(label='Apelido e notas',command=lambda:h.notes(identity))
        for title, action in ((tr('ui_535bc78c9148'), self.launch), (tr('ui_64d04acedf37'), lambda: self.action('/reconnect')), (tr('ui_f00fa760c1ff'), self.close_selected), (tr('ui_0eecac926ef6'), lambda: self.action('/pause')), (tr('ui_64feb1dcfd4a'), self.rejoin), (tr('ui_4dc412e47058'), lambda: self.copy_account('username')), (tr('ui_e4b299310335'), lambda: self.copy_account('userId')), (tr('ui_6dd94e23a8f9'), self.connection_details), (tr('ui_4bd4ea834263'), self.remove)):
            menu.add_command(label=display(title), command=action)
        menu.add_separator()
        menu.add_command(label=display(tr('export_cookie_menu')), command=lambda: self.export_account('cookie'))
        menu.add_command(label=display(tr('export_combined_menu')), command=lambda: self.export_account('combined'))
        theme.apply(menu, self.palette, getattr(self, 'ui_scale', 1.0))
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()

    def load_profile(self, event=None):
        ids = self.ids()
        if len(ids) != 1:
            return
        row = self.rows.get(str(ids[0]), {})
        if getattr(self, 'profile_dirty', False):
            previous = getattr(self, 'current_profile_id', None)
            if previous == ids[0]:
                return
            if not show_message(self,'askyesno',tr('ui_c068d5ebc43c'), tr('ui_5b739f1b1071'), parent=self.root):
                if previous is not None:
                    self.table.selection_set(str(previous))
                return
        self.profile_dirty = False
        self.current_profile_id = ids[0]
        profile = row.get('profile', {})
        for key, field in (('place', self.place), ('delay', self.rejoin_delay), ('max_attempts', self.max_attempts), ('fps', self.profile_fps), ('width', self.dimensions['width']), ('height', self.dimensions['height'])):
            if key in profile:
                field.delete(0, 'end')
                field.insert(0, str(profile[key]))

    def auth_check(self):
        ids = self.ids()
        if len(ids) != 1:
            self.notice.config(text=tr('ui_0137ccddb484'))
            return
        try:
            place = int(self.place.get().strip())
        except ValueError:
            self.notice.config(text=tr('ui_56087a9cfb50'))
            return

        def show(value):
            body = self.dialog(tr('ui_f26a20b05946'))
            result = value['result']
            lines = [result.get('message', ''), tr('ui_a5b7f76f00d1') + result.get('stage', '—'), tr('ui_42c7f57fcc0c') + (tr('ui_84fb9bfc81c8') if result.get('sessionValid') else tr('ui_72534bbb0ce3')), tr('ui_de80e6064caa') + str(result.get('ticketHTTP', '—')), tr('ui_108f168241ae') + (tr('ui_84fb9bfc81c8') if result.get('ticketIssued') else tr('ui_72534bbb0ce3')), tr('ui_d3ef9834724f') + (tr('ui_84fb9bfc81c8') if result.get('challenge') else tr('ui_72534bbb0ce3')), tr('ui_6c4122b22412')]
            self.show_timeline(body, [(tr('ui_de10fc0cb78c'), tr('ui_ffe684233936') if result.get('sessionValid') else result.get('message', tr('ui_0a6a9a312143')), bool(result.get('sessionValid'))), (tr('ui_a7677e84b666'), tr('ui_b7c45bc195b8') + str(result.get('ticketHTTP', '—')), bool(result.get('ticketIssued'))), (tr('ui_dd77aceafb55'), tr('ui_6512cf4c7229'), None)])
            self.label(body, result.get('message', ''), wrap=520).pack(anchor='w', pady=8)
        self.run('/auth-check', {'id': ids[0], 'place': place}, show)

    def diagnostic(self):

        def show(value):
            body = self.dialog(tr('ui_41c95b03ecdf'))
            field = tk.Text(body, height=18, wrap='word', bg=BG, fg=TEXT)
            checks = value.get('checks', [])
            lines = []
            for check in checks:
                if isinstance(check, dict):
                    status = {'ok': 'OK', 'attention': 'ATENÇÃO', 'failed': 'FALHOU'}.get(check.get('status'), 'INFO')
                    lines.append(f"{status} · {check.get('title', 'Verificação')}\n{check.get('detail', '')}" +
                                 (f"\nComo corrigir: {check['action']}" if check.get('action') else ''))
                else:
                    lines.append(str(check))
            report = '\n\n'.join(lines)
            if hasattr(self,'features'):report=self.features.text(report)
            field.insert('1.0', report)
            field.config(state='disabled')
            field.pack(fill='both', expand=True)

            def copy():
                self.root.clipboard_clear()
                self.root.clipboard_append(report)
            self.button(body, tr('ui_3e3d40fc0898'), copy).pack(anchor='w', pady=8)
        self.run('/diagnostic', {}, show)

    def launch(self):
        self.action('/launch')

    def rejoin(self):
        self.action('/rejoin')

    def remove(self):
        ids = self.ids()
        if ids and show_message(self,'askyesno',tr('ui_915139432d7a'), tr('ui_aa12f23b4391'), parent=self.root):
            self.schedule_remove(ids)

    def import_dialog(self):
        import accounts
        body = self.dialog(tr('ui_e2b278f1e9c9'))
        window = body.winfo_toplevel()
        self.label(body, tr('ui_26759906aba4'), color=MUTED).pack(anchor='w')
        field = self.entry(body)
        field.config(show='•')
        field.pack(fill='x', pady=8)
        status = self.label(body, tr('ui_5f139ed2a0f3'), color=MUTED, wrap=520)
        status.pack(anchor='w')
        results = tk.Text(body, height=8, bg=BG, fg=TEXT, state='disabled', wrap='word')
        results.pack(fill='both', expand=True, pady=8)
        session_lines = []

        def validate(event=None):
            session_lines[:] = [line.strip().removeprefix('.ROBLOSECURITY=') for line in field.get().splitlines() if line.strip()]
            count = sum((accounts.valid_cookie(value) for value in session_lines))
            status.config(text=tr('ui_fabd0dd0650d', p0=count, p1=len(session_lines)))

        def paste():
            try:
                value = self.root.clipboard_get()
            except tk.TclError:
                return 'break'
            field.delete(0, 'end')
            field.insert(0, value)
            validate()
            return 'break'
        field.bind('<<Paste>>', lambda event: paste())
        field.bind('<KeyRelease>', validate)
        self.button(body, tr('ui_96329e05c2b2'), paste).pack(anchor='w')

        def show(value):
            if results.winfo_exists():
                results.config(state='normal')
                results.delete('1.0', 'end')
                results.insert('end', '\n'.join(value['results']))
                results.config(state='disabled')

        def submit():
            validate()
            if not session_lines or len(session_lines) > 100 or any((not accounts.valid_cookie(value) for value in session_lines)):
                status.config(text=tr('ui_39f990a0255e'))
                return
            payload = '\n'.join(session_lines)
            session_lines.clear()
            field.delete(0, 'end')
            self.run('/import', {'cookies': payload}, show)
        self.button(body, tr('ui_15581fd26db3'), submit, True).pack(anchor='w', pady=8)

        def close():
            field.delete(0, 'end')
            session_lines.clear()
            window.destroy()
        window.protocol('WM_DELETE_WINDOW', close)

    def heartbeat(self):
        if hasattr(self,'hb'):
            from heartbeat.window import show
            return show(self)

        def show(value):
            body = self.dialog(tr('ui_03083e37918b'))
            field = tk.Text(body, bg=BG, fg=TEXT, relief='flat', height=9)
            field.insert('1.0', value['script'])
            field.config(state='disabled')
            field.pack(fill='both', expand=True)

            def copy():
                self.root.clipboard_clear()
                self.root.clipboard_append(value['script'])
                button.config(text=tr('ui_65298c0ca89c'))
            button = self.button(body, tr('ui_3886f3e4fef2'), copy, True)
            button.pack(anchor='w', pady=(8, 0))
        self.run('/script', {}, show)

    def check_startup_update(self, repo):
        self.pending = True
        self.notice.config(text=tr('ui_fdd545991bf1'))

        def checked(value, error):
            self.pending = False
            self.last_check = time.strftime('%H:%M')
            self.render_update_chip(value,error)
            if error:
                self.notice.config(text=tr('ui_948fd9776678', p0=error))
            elif value['newer'] and value['installable']:
                self.run('/install', {'repo': repo}, lambda _: self.root.destroy())
            else:
                self.notice.config(text=tr('ui_e7d7503dbf9d') if not value['newer'] else tr('ui_727e0859e9f5'))
        self.dispatch('/check', {'repo': repo}, checked)

    def fps_dialog(self):
        import ui_services
        body = self.dialog(tr('ui_7c87e63a566b'))
        if hasattr(self,'global_fps'):
            def open_global():
                body.winfo_toplevel().destroy()
                self.global_fps.open()
            self.button(body,'Limite de FPS global →',open_global).pack(anchor='w',pady=(0,10))
        self.label(body, tr('ui_87c62e925c13'), wrap=520).pack(anchor='w')
        field = self.entry(body)
        field.insert(0, '10')
        field.pack(fill='x', pady=8)
        status = self.label(body, '', wrap=520)
        status.pack(anchor='w')

        def change(remove=False):
            if self.pending:
                return
            try:
                fps = None if remove else int(field.get().strip())
            except ValueError:
                status.config(text=tr('ui_c87f47b0379f'))
                return
            self.pending = True
            status.config(text=tr('ui_8e17a2d6a309'))

            def worker():
                try:
                    result, error = (ui_services.change_fps(fps), None)
                except (ValueError, OSError):
                    result, error = (None, tr('ui_674bc24175c4'))
                self.events.put((done, result, error))

            def done(value, error):
                self.pending = False
                if status.winfo_exists():
                    status.config(text=error or value)
            Thread(target=worker, daemon=True).start()
        self.button(body, tr('ui_33ddeca17240'), change, True).pack(anchor='w', pady=8)
        self.button(body, tr('ui_4f436eaf3113'), lambda: change(True)).pack(anchor='w')

    def updates(self):
        body = self.dialog(tr('ui_cfeb11c07f77'))
        repo = self.state.get('repo', '').strip()
        status = self.label(body, f"Instalada: v{self.state.get('version', '—')} · versão publicada ainda não verificada.", color=MUTED, wrap=520)
        status.pack(anchor='w', pady=(0, 8))
        install = self.button(body, 'Atualizar', lambda: None, True)
        install.config(state='disabled')
        install._sk_reason = tr('ref_update_disabled')
        repair = self.button(body, 'Reparar / reinstalar', lambda: None)
        repair.config(state='disabled')

        def check():
            install.config(state='disabled')
            repair.config(state='disabled')

            def checked(value):
                self.last_check = time.strftime('%H:%M')
                self.render_update_chip(value)
                if not install.winfo_exists():
                    return
                state = 'Atualização disponível.' if value['newer'] else 'Versão atual.' if value.get('sameVersion') else 'A versão publicada difere da instalada.'
                status.config(text=f"Instalada: v{value['installed']} · Publicada: v{value['available']} · {state}")
                if value['newer'] and value['installable']:
                    install.config(state='normal', command=lambda: apply(False))
                if value.get('repairable'):
                    repair.config(state='normal', command=lambda: apply(True))
                elif value['newer']:
                    status.config(text=status.cget('text') + ' Esta edição precisa do instalador publicado.')
            self.run('/check', {'repo': repo}, checked)
        self.button(body, tr('ui_c876601f11fe'), check).pack(anchor='w', pady=8)
        install.pack(anchor='w')
        repair.pack(anchor='w', pady=(8, 0))
        if getattr(self,'features',None):
            from features.releases import controls
            controls(self.features,body)

        def apply(is_repair):
            prompt = 'Reinstalar a versão publicada para reparar os arquivos? O app será reiniciado.' if is_repair else 'Instalar a atualização e reiniciar o SK Rejoin?'
            if show_message(self,'askyesno',tr('ui_cfeb11c07f77'), prompt, parent=body.winfo_toplevel()):
                self.run('/install', {'repo': repo, 'repair': is_repair}, lambda _: self.root.destroy())

    def add_tray(self, hide):
        utilities=self.root.nametowidget(self.menubar.entrycget(1,'menu'))
        utilities.add_command(label=display(tr('ui_65d2e388ad8c')),command=hide)

    def history(self):

        def show(value):
            body = self.dialog('Central de atividade')
            h=getattr(self,'features',None)
            if h and h.on('stats'):self.button(body,'Estatísticas',h.statistics).pack(anchor='w')
            if h and h.hidden_data:
                value=dict(value,entries=[{k:h.text(str(v)) if k in ('event','account','accountName','placeId','jobId','userId') else v for k,v in row.items()} for row in value['entries']])
            field = tk.Text(body, bg=BG, fg=TEXT, relief='flat', wrap='word')
            controls = tk.Frame(body, bg=BG)
            controls.pack(fill='x', pady=(0, 6))
            query = tk.StringVar()
            account = tk.StringVar(value='Todas')
            category = tk.StringVar(value='Todas')
            search = self.entry(controls)
            search.configure(textvariable=query)
            search.pack(side='left', fill='x', expand=True, padx=(0, 6))
            accounts_list = ['Todas'] + sorted({str(row.get('accountName') or row.get('account', '')) for row in value['entries']})
            ttk.Combobox(controls, textvariable=account, values=accounts_list, state='readonly', width=14).pack(side='left', padx=3)
            ttk.Combobox(controls, textvariable=category, values=['Todas', 'heartbeat', 'erro', 'ação', 'sistema'], state='readonly', width=12).pack(side='left', padx=3)
            field.pack(fill='both', expand=True)

            def render(*_):
                entries = list(reversed(value['entries']))
                needle = query.get().casefold().strip()
                if account.get() != 'Todas':
                    entries = [row for row in entries if (row.get('accountName') or row.get('account')) == account.get()]
                if category.get() != 'Todas':
                    entries = [row for row in entries if row.get('category', 'ação') == category.get()]
                if needle:
                    entries = [row for row in entries if needle in ' '.join(str(v) for v in row.values()).casefold()]
                report = f"SK Rejoin v{self.state.get('version', '—')} · {self.state.get('appVisibility', 'estado indisponível')}\n\n" + '\n'.join(f"{row.get('time', '—')} · {row.get('accountName') or row.get('account', '—')} · {row.get('event', '')} · Place {row.get('placeId') or '—'} · Job {row.get('jobId') or '—'} · Heartbeat {row.get('heartbeatAge') if row.get('heartbeatAge') is not None else '—'}" for row in entries)
                field.config(state='normal')
                field.delete('1.0', 'end')
                field.insert('1.0', report or tr('ui_146f2675d357'))
                field.config(state='disabled')
                return report

            query.trace_add('write', render)
            account.trace_add('write', render)
            category.trace_add('write', render)
            report = render()
            self.button(body, 'Copiar diagnóstico', lambda: (self.root.clipboard_clear(), self.root.clipboard_append(render()))).pack(anchor='w', pady=8)
        self.run('/history', {}, show)

    def manual_dialog(self, linked_name=None):
        import asyncio
        import browser_login
        if self.pending:
            self.notice.config(text=tr('ui_44b13386cdc7'))
            return
        expected_username = linked_name or getattr(self, 'discord_requested_username', None)
        self.discord_requested_username = None
        body = self.dialog(tr('ui_edf5c6542395'))
        window = body.winfo_toplevel()
        self.label(body, tr('ui_52e6c2b99cd7'), wrap=580).pack(anchor='w', pady=6)
        self.label(body, tr('ui_4bf1189d42bd'), color=MUTED, wrap=580).pack(anchor='w', pady=6)
        status = self.label(body, tr('ui_06dd1d4a5c9b'), color=MINT, wrap=580)
        status.pack(anchor='w', pady=12)
        cancel = Event()
        self.pending = True

        def report(name, message):
            if status.winfo_exists():
                status.config(text=message)

        def finished(value, error):
            self.pending = False
            if status.winfo_exists() and error:
                status.config(text=error)
            if not error:
                self.refresh()

        def worker():
            error = None
            try:
                asyncio.run(browser_login.import_batch([(expected_username, None)], cancel, lambda name, message: self.events.put((report, name, message))))
            except Exception:
                error = tr('ui_256f2514a9d1')
            self.events.put((finished, None, error))

        def close():
            cancel.set()
            window.destroy()
        self.button(body, tr('ui_c111e0ab9ddb'), close).pack(anchor='w', pady=8)
        window.protocol('WM_DELETE_WINDOW', close)
        Thread(target=worker, daemon=True).start()

    def password_dialog(self):
        import asyncio
        import accounts
        import browser_login
        body = self.dialog(tr('ui_9e77511a41de'))
        window = body.winfo_toplevel()
        scale = getattr(self, 'ui_scale', 1.0)
        available_x, available_y, available_width, available_height = theme.work_area(self.root)
        window.geometry(f'{min(round(700 * scale), available_width - 80)}x{min(round(530 * scale), available_height - 100)}{available_x + 30:+d}{available_y + 30:+d}')
        self.label(body, tr('ui_0d65d5bd75f8'), color=MUTED, wrap=640).pack(anchor='w')
        self.label(body, tr('ui_87d64705d9e0'), color=MUTED, wrap=640).pack(anchor='w', pady=(8, 3))
        pasted = tk.Text(body, bg=BG, fg=TEXT, insertbackground=TEXT, height=10, wrap='none', font=('Consolas', 10), undo=False)
        pasted.pack(fill='x', pady=(0, 6))
        detected = self.label(body, tr('ui_d6ccf5959d79'), color=MUTED, wrap=640)
        detected.pack(anchor='w')

        def recognize(event=None):
            if not pasted.edit_modified():
                return
            pasted.edit_modified(False)
            text = pasted.get('1.0', 'end-1c')
            if not text.strip():
                detected.config(text=tr('ui_d6ccf5959d79'))
                return
            try:
                rows = browser_login.parse_credentials(text)
                detected.config(text=tr('ui_824c6db4a139', p0=len(rows)))
            except ValueError as error:
                detected.config(text=str(error))
        pasted.tag_configure('invalid', underline=True)
        original_recognize = recognize

        def recognize(event=None):
            original_recognize(event)
            pasted.tag_remove('invalid', '1.0', 'end')
            for index, line in enumerate(pasted.get('1.0', 'end-1c').splitlines(), 1):
                if line.strip():
                    nick, separator, password = line.partition(':')
                    if not separator or not accounts.USERNAME.fullmatch(nick.strip()) or (not password):
                        pasted.tag_add('invalid', f'{index}.0', f'{index}.end')
        pasted.bind('<<Modified>>', recognize)
        pasted.focus_set()
        status = self.label(body, '', color=MINT, wrap=640)
        status.pack(anchor='w', pady=8)
        cancel = Event()
        messages = {}

        def report(nick, message):
            if status.winfo_exists():
                messages[nick] = message
                status.config(text='\n'.join((tr('ui_9482534b8f4b', p0=name, p1=text) for name, text in messages.items())))

        def submit():
            if self.pending:
                status.config(text=tr('ui_44b13386cdc7'))
                return
            try:
                credentials = browser_login.parse_credentials(pasted.get('1.0', 'end-1c'))
            except ValueError as error:
                status.config(text=str(error))
                return
            if not credentials or len(credentials) > 6 or any((not accounts.USERNAME.fullmatch(nick) or not password for nick, password in credentials)):
                status.config(text=tr('ui_1f6d67e3de37'))
                return
            if len({nick.casefold() for nick, _ in credentials}) != len(credentials):
                status.config(text=tr('ui_d7c008e1ada6'))
                return
            pasted.delete('1.0', 'end')
            self.pending = True
            start.config(state='disabled')
            messages.clear()
            status.config(text=tr('ui_8687121b598f'))

            def worker():
                error = None
                try:
                    asyncio.run(browser_login.import_batch(credentials, cancel, lambda nick, message: self.events.put((report, nick, message))))
                except Exception:
                    error = tr('ui_7b099710f8f8')
                self.events.put((finished, None, error))

            def finished(_, error):
                self.pending = False
                if status.winfo_exists():
                    start.config(state='normal')
                    if error:
                        status.config(text=error)
                if not error:
                    self.refresh()
            Thread(target=worker, daemon=True).start()
        start = self.button(body, tr('ui_811469e372ac'), submit, True)
        start.pack(anchor='w')

        def close():
            cancel.set()
            pasted.delete('1.0', 'end')
            window.destroy()
        window.protocol('WM_DELETE_WINDOW', close)
