"""Translate display strings only. Use stable Portuguese keys for app state."""
from lang_pt_br import CATALOG,tr
from lang_en import TEXT

language='pt-BR'


def configure(value):
    global language
    language='en' if value=='en' else 'pt-BR'


def display(value):
    if language!='en' or not isinstance(value,str):return value
    return TEXT.get(value,value)


def settings(h):
    def save(d):
        h.personal.save(language='en' if d['language']=='English' else 'pt-BR')
        h.notice('Reabra o app para aplicar o idioma. / Restart to apply the language.')
    options=['Português (Brasil)','English']
    if h.personal.data.get('language')=='en':options.reverse()
    return h.form(display('Idioma'),[('language','Idioma / Language · reinicie o app / restart required',options)],save)
