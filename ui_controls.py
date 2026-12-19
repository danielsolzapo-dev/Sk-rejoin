"""Botões de canvas com cantos moderadamente arredondados para o app."""
import tkinter as tk
from tkinter import font as tkfont


class RoundedButton(tk.Canvas):
    def __init__(self, parent, text, command, palette, scale=1.0, primary=False, nav=False, width=None, height=None):
        self.text = text
        self.command = command
        self.palette = dict(palette)
        self.primary = primary
        self.nav = nav
        self.active = False
        self.enabled = True
        self.scale = max(.75, float(scale))
        text_font = tkfont.Font(root=parent, family='Segoe UI', size=9)
        width = int(width) if width is not None else max(round(68*self.scale), text_font.measure(str(text)) + round(28*self.scale))
        height = int(height) if height is not None else round(34*self.scale)
        super().__init__(parent, height=height, width=width,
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
        command = kwargs.pop('command', None)
        width = kwargs.pop('width', None)
        if text is not None:
            self.text = text
            if 'width' not in kwargs:
                font = tkfont.Font(root=self, family='Segoe UI', size=9)
                self.configure(width=max(round(68*self.scale), font.measure(str(text))+round(28*self.scale)))
        if command is not None:
            self.command = command
        if width is not None:
            kwargs['width'] = width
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
        if key == 'command':
            return self.command
        return super().cget(key)

    def __getitem__(self, key):
        return self.cget(key)

    def __setitem__(self, key, value):
        self.config(**{key: value})

    def invoke(self):
        if self.enabled and self.command:
            return self.command()
        return None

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
        elif getattr(self, '_hovering', False) and not self.active and not self.primary:
            fill = self.palette['hover']
        self.delete('all')
        inset = max(1, round(self.scale))
        radius = min(round(7*self.scale), height//2)
        x1, y1, x2, y2 = inset, inset, width-inset, height-inset
        points = (x1+radius,y1, x2-radius,y1, x2,y1, x2,y1+radius,
                  x2,y2-radius, x2,y2, x2-radius,y2, x1+radius,y2,
                  x1,y2, x1,y2-radius, x1,y1+radius, x1,y1)
        outline = self.palette['accent'] if self.focus_get() is self else self.palette['border']
        if self.nav:
            self.config_nav(width,height)
            return
        self.create_polygon(points, smooth=True, splinesteps=20, fill=fill,
                            outline=outline, width=max(1, round(self.scale)))
        self.paint_caption(width,height,foreground,('Segoe UI',9))

    def paint_caption(self,width,height,color,font):
        text=self.text
        x=width/2
        if getattr(self,'sk_symbol',None):
            from ui_brand import icon
            image=icon(self,self.sk_symbol,min(16*self.scale,height-6))
            if image:
                text=text.removeprefix('♧  ')
                size=tkfont.Font(root=self,font=font).measure(text)
                gap=image.width()+4
                if size+gap+4<=width:
                    self.create_image(x-(size+4)/2,height/2,image=image)
                    x+=gap/2
        self.create_text(x,height/2,text=text,fill=color,font=font,anchor='center')

    def config_nav(self,width,height):
        p=self.palette
        active=self.active or self.focus_get() is self
        color=p['accent'] if active else p['text']
        self.create_rectangle(0,0,width,height,fill=p['hover' if getattr(self,'_hovering',False) else 'surface'],outline='')
        if active:
            self.create_line(10,height-2,width-10,height-2,fill=color,width=3)
        self.paint_caption(width,height,color,('Segoe UI',9,'bold' if active else 'normal'))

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
