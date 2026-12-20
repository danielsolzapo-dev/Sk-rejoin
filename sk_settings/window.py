"""Settings presentation. All values and commands belong to the desktop."""
import tkinter as tk
import unicodedata
from .components import Card, Icon, Metrics, SearchBox, SideMenu, ToggleRow, ThemeTile
from .themes import Theme, blend, contrast
from ui_text import display

ENABLED = True  # False restores the original settings layout.
HEADERS = (
    ('Preferências do aplicativo', 'Ajuste a aparência e o comportamento do SK Rejoin.', 'sliders'),
    ('Roblox', 'Configurações do cliente Roblox.', 'roblox'),
    ('Aparência', 'Personalize o visual do SK Rejoin do seu jeito.', 'palette'),
    ('Preferências avançadas', 'Recursos avançados, integrações e manutenção.', 'sliders'),
)
DESCRIPTIONS = {
    'internet': 'Aguarde a conexão voltar antes de tentar reconectar.',
    'causes': 'Ajuste as tentativas conforme a causa da desconexão.',
    'recovery': 'Permita recuperar o estado salvo após uma interrupção.',
    'backup': 'Disponibilize a exportação e a restauração protegidas em Recursos.',
    'privacy': 'Disponibilize o bloqueio por PIN e a ocultação de dados.',
    'avatars': 'Use as iniciais quando a imagem não estiver disponível ou em privacidade.',
    'logs': 'Limite o tamanho e o tempo de retenção dos arquivos de registro.',
}


def colors(p):
    dark = contrast(p['bg'], '#FFFFFF') > 3
    return Theme('SK', p['primary'], p['accent'], p['bg'], p['surface'], p['selection'],
                 p['border'], p['text'], p['muted'], blend(p['bg'], p['surface'], .52),
                 p['field'], blend(p['surface'], p['text'], .38), p['primary_text'],
                 '#FFFFFF' if contrast(p['primary'], '#FFFFFF') > 2 else '#15141A',
                 p['bg'], p['bg'], dark)


def folded(value):
    return ''.join(c for c in unicodedata.normalize('NFD', value.casefold())
                   if not unicodedata.combining(c))


def descendants(root):
    for child in root.winfo_children():
        yield child
        yield from descendants(child)


class Switch(ToggleRow):
    def configure(self, cnf=None, **kwargs):
        if 'state' in kwargs:
            self.toggle.disabled = kwargs.pop('state') == 'disabled'
            self.toggle.draw()
            if not kwargs:
                return
        return super().configure(cnf, **kwargs)

    def invoke(self):
        return self.toggle.invoke()


def switch(ui, parent, text, variable, command=None, description='', classic=tk.Checkbutton, **kw):
    view = getattr(ui, 'preferences_view', None)
    if view is None:
        return classic(parent, text=text, variable=variable, command=command, **kw)
    return Switch(parent, view.t, view.m, display(text), display(description), variable,
                  command, animate=view.duration)


def section(ui, page, title='', glyph='', description=''):
    view = getattr(ui, 'preferences_view', None)
    if view is None:
        return page
    card = Card(page, view.t, view.m, display(title), display(description), glyph, padding=13)
    card.pack(fill='x', padx=view.m.p(4), pady=view.m.p(6))
    return card.body


class Preferences:
    def __init__(self, ui, parent, content):
        self.ui, self.parent = ui, parent
        self.t, self.m = t, m = colors(ui.palette), Metrics(ui.ui_scale)
        self.active = -1
        self.pending = None
        self.highlight = None
        self.menu = None
        self.header = tk.Frame(content, bg=t.bg)
        self.header.pack(fill='x', pady=(0, m.p(8)))
        self.query = tk.StringVar(parent)
        self.search = SearchBox(self.header, t, m, self.query, self.find)
        self.search.pack(side='right', padx=(m.p(8), 0))
        self.heading = tk.Frame(self.header, bg=t.bg)
        self.heading.pack(fill='x', expand=True)
        win = ui.settings_window
        win.bind('<Control-f>', lambda e: self.search.focus(), add='+')
        self.search.entry.bind('<Return>', lambda e: self.find(True))
        win.bind('<MouseWheel>', self.wheel, add='+')
        self.header.bind('<Configure>', lambda e: self.search.config(
            width=min(m.p(260), max(m.p(162), int(e.width*.40)))))
        self.make_menu()

    def privacy(self, hidden):
        for key in ('guild_id', 'user_id', 'channel_id'):
            self.ui.discord_fields[key].configure(show='•' if hidden else '')

    def duration(self):
        prefs = self.ui.ui_prefs
        return (90 if prefs.get('animationIntensity') == 'reduzida' else 165) if prefs.get('effectsEnabled', True) else 0

    def make_menu(self):
        if self.menu:
            self.menu.destroy()
        names = [name for name, _ in SideMenu.ITEMS]
        self.menu = SideMenu(self.parent, self.t, self.m, names[max(0, self.active)],
                             lambda name: self.ui.select_config_section(names.index(name)))
        self.menu.grid(row=0, column=0, sticky='nsew', padx=(0, 1))
        self.ui.config_nav_buttons = list(self.menu.buttons.values())

    def wheel(self, event):
        if event.widget.winfo_class() in ('Scale', 'TCombobox'):
            return
        _, canvas, _ = self.ui.config_page_scroll[self.active]
        if canvas.yview() != (0., 1.):
            canvas.yview_scroll(-int(event.delta/120), 'units')
        return 'break'

    def refresh(self, index):
        t, m = self.t, self.m
        updated = colors(self.ui.palette)
        if t != updated:
            vars(t).update(vars(updated))
            self.make_menu()
            self.search.configure(bg=t.bg)
            self.search.redraw()
            self.header.config(bg=t.bg)
            self.heading.config(bg=t.bg)
            for w in descendants(self.ui.config_sections):
                if isinstance(w, Card):
                    w.configure(bg=t.bg)
                    w.body.configure(bg=t.surface)
                    w._draw()
                elif isinstance(w, Switch):
                    w.highlight(False)
                    w.toggle.draw()
                elif isinstance(w, Icon):
                    for item in w.find_all():
                        role = 'fill' if w.type(item) in ('line','text','polygon') else 'outline'
                        w.itemconfigure(item, **{role:t.secondary})
            self.active = -1
        if index == self.active:
            return
        self.active = index
        self.menu.active = SideMenu.ITEMS[index][0]
        for button in self.menu.buttons.values():
            button.redraw()
        for w in self.heading.winfo_children():
            w.destroy()
        title, desc, glyph = HEADERS[index]
        Icon(self.heading, t, m, glyph, 27).pack(side='left', anchor='n', padx=(0, m.p(8)))
        for text, size, weight, color in [(title, 19, 'bold', t.text), (desc, 11, 'normal', t.muted)]:
            label = tk.Label(self.heading, text=display(text), font=m.font(size, weight),
                             fg=color, bg=t.bg, anchor='w', justify='left')
            label.pack(fill='x')
            label.bind('<Configure>', lambda e: e.widget.configure(wraplength=max(60, e.width-4)))
        if self.duration() and self.ui.settings_window.winfo_viewable():
            self.fade(self.duration(), index)

    def fade(self, duration, index, step=0):
        if self.active != index:
            return
        text = self.heading.winfo_children()[1]
        text.config(fg=blend(self.t.muted, self.t.text, step/8))
        if step < 8:
            self.heading.after(duration//8, self.fade, duration, index, step+1)

    def find(self, advance=False):
        term = folded(self.query.get().strip())
        if self.pending:
            self.parent.after_cancel(self.pending)
            self.pending = None
        matches = []
        # Only static captions. Never read an Entry, path, token or account value.
        if term:
            for i, (shell, canvas, _) in enumerate(self.ui.config_page_scroll):
                if term == folded(display(SideMenu.ITEMS[i][0])):
                    matches.insert(0, (i, canvas, canvas))
                for w in descendants(shell):
                    if w is self.ui.discord_status_label or w is self.ui.config_multi:
                        continue
                    if isinstance(w, (tk.Label, tk.Button, tk.LabelFrame)) or getattr(w, '_rounded_button', False):
                        caption = w.cget('text')
                    elif isinstance(w, ThemeTile):
                        caption = w.name
                    else:
                        continue
                    if term in folded(str(caption)) and w.winfo_manager():
                        matches.append((i, canvas, w))
        if isinstance(self.highlight, Switch):
            self.highlight.highlight(False)
        self.search.entry.config(fg=self.t.text if matches or not term else self.ui.palette['error'])
        if not matches:
            self.highlight = None
            return
        self.position = (self.position+1) % len(matches) if advance and hasattr(self, 'position') else 0
        i, canvas, w = matches[self.position]
        self.ui.select_config_section(i)
        def reveal():
            self.pending = None
            if self.active != i or w is canvas:
                return
            target = w
            while target is not canvas and not isinstance(target, Switch):
                target = target.master
            if isinstance(target, Switch):
                target.highlight()
                self.highlight = target
            height = max(1, canvas.bbox('all')[3])
            canvas.yview_moveto((w.winfo_rooty()-canvas.winfo_rooty()+canvas.canvasy(0)-self.m.p(42))/height)
        self.pending = self.parent.after(65, reveal)
