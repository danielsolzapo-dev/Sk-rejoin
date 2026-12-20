"""Tokens de cor centralizados, compartilhados por todos os componentes."""
from dataclasses import dataclass

@dataclass
class Theme:
    name: str
    accent: str
    secondary: str
    bg: str
    surface: str
    selected: str
    border: str
    text: str
    muted: str
    sidebar: str
    field: str
    off: str
    on_accent: str
    knob: str
    titlebar: str
    shadow: str
    dark: bool = True

def blend(a, b, ratio):
    return '#' + ''.join(f'{round(int(a[i:i+2],16)*(1-ratio)+int(b[i:i+2],16)*ratio):02X}' for i in (1,3,5))

def luminance(color):
    values = [int(color[i:i+2],16)/255 for i in (1,3,5)]
    values = [v/12.92 if v <= .04045 else ((v+.055)/1.055)**2.4 for v in values]
    return sum(a*b for a,b in zip(values,(.2126,.7152,.0722)))

def contrast(a,b):
    x,y = sorted((luminance(a),luminance(b)))
    return (y+.05)/(x+.05)

def dark_theme(name, accent, second, selection):
    fg = max(('#FFFFFF','#08080C'), key=lambda c: contrast(c,accent))
    return Theme(name,accent,second,'#0B0B12','#191824',selection,'#343142','#FFFFFF',
                 '#C0BDCD','#12101D','#151420','#676571',fg,'#FFFFFF','#0B0B12','#08080E')

THEMES = {
    'Violeta': dark_theme('Violeta','#8B5CF6','#A78BFA','#2B2048'),
    'Azul': dark_theme('Azul','#478CEB','#96C4FF','#182E50'),
    'Verde menta': dark_theme('Verde menta','#49DBAC','#8BE9C7','#163D32'),
    'Rosa': dark_theme('Rosa','#E56CB5','#FFB0DE','#3F2037'),
    'Vermelho': dark_theme('Vermelho','#F06B78','#FFA6AF','#3D2027'),
    'Laranja': dark_theme('Laranja','#F39B58','#FFD0A9','#40291B'),
    'Preto e branco': dark_theme('Preto e branco','#D7D7DF','#E3E3E9','#303037'),
    'Branco e preto': Theme('Branco e preto','#713DD8','#5831B4','#F7F7FA','#FFFFFF',
                            '#E6DCFC','#C6C3CE','#15141A','#4C4956','#EEEEF3','#FBFBFD',
                            '#73717B','#FFFFFF','#FFFFFF','#171720','#E5E3EA',False),
}
