"""Small rounded canvas controls used by the settings surface."""
import tkinter as tk


class RoundedButton(tk.Canvas):
    def __init__(self, parent, text, command, palette, scale=1.0, primary=False, nav=False):
        self.text = text
        self.command = command
        self.palette = dict(palette)
        self.primary = primary
        self.nav = nav
        self.active = False
        self.enabled = True
        self.scale = max(.75, float(scale))
        super().__init__(parent, height=round(34*self.scale), width=round(126*self.scale),
                         bg=parent.cget('bg'), highlightthickness=0, borderwidth=0, takefocus=True,
                         cursor='hand2')
        self._rounded_button = True
        self.bind('<Configure>', self._draw, add='+')
        self.bind('<Enter>', self._hover_in, add='+')
        self.bind('<Leave>', self._hover_out, add='+')
        self.bind('<ButtonRelease-1>', self._invoke, add='+')
        self.bind('<Return>', self._invoke, add='+')
        self.bind('<space>', self._invoke, add='+')
        self.bind('<FocusIn>', self._draw, add='+')
        self.bind('<FocusOut>', self._draw, add='+')
        self._draw()

    def config(self, cnf=None, **kwargs):
        if cnf:
            kwargs.update(cnf)
        text = kwargs.pop('text', None)
        state = kwargs.pop('state', None)
        if text is not None:
            self.text = text
        if state is not None:
            self.enabled = str(state) != 'disabled'
            self.configure(cursor='hand2' if self.enabled else 'arrow')
        result = super().config(**kwargs) if kwargs else None
        self._draw()
        return result

    configure = config

    def cget(self, key):
        if key == 'text':
            return self.text
        if key == 'state':
            return 'normal' if self.enabled else 'disabled'
        return super().cget(key)

    def set_palette(self, palette, active=None):
        self.palette = dict(palette)
        if active is not None:
            self.active = bool(active)
        self._draw()

    def _colors(self):
        p = self.palette
        if self.nav:
            if self.active:
                return p['primary'], p.get('primary_text', '#ffffff')
            return p['surface'], p['muted']
        if self.primary:
            return p['primary'], p.get('primary_text', '#ffffff')
        return p['button'], p['text']

    def _draw(self, _event=None):
        if not self.winfo_exists():
            return
        width = max(1, self.winfo_width())
        height = max(1, self.winfo_height())
        fill, foreground = self._colors()
        if not self.enabled:
            foreground = self.palette['muted']
        elif getattr(self, '_hovering', False) and not self.active:
            fill = self.palette['hover']
        self.delete('all')
        inset = max(1, round(self.scale))
        radius = min(round(7*self.scale), height//2)
        x1, y1, x2, y2 = inset, inset, width-inset, height-inset
        points = (x1+radius,y1, x2-radius,y1, x2,y1, x2,y1+radius,
                  x2,y2-radius, x2,y2, x2-radius,y2, x1+radius,y2,
                  x1,y2, x1,y2-radius, x1,y1+radius, x1,y1)
        outline = self.palette['accent'] if self.focus_get() is self else self.palette['border']
        self.create_polygon(points, smooth=True, splinesteps=20, fill=fill,
                            outline=outline, width=max(1, round(self.scale)))
        self.create_text(width//2, height//2, text=self.text,
                         fill=foreground, font=('Segoe UI', 9), anchor='center')

    def _hover_in(self, _event=None):
        self._hovering = True
        self._draw()

    def _hover_out(self, _event=None):
        self._hovering = False
        self._draw()

    def _invoke(self, _event=None):
        if self.enabled and self.command:
            self.command()
        return 'break'
