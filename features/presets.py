"""Versioned local controls. Profile data stays untouched."""
from copy import deepcopy
from pathlib import Path
import re
from .storage import load,write
from .window_layout import MODES,arrange

DEFAULTS = {
    'layout':dict(mode=MODES[0],screen='',taskbar=True,margin=8,auto=False),
    'rules':dict(battery=False,cpu=0,ram=0,schedule=False,start='22:00',end='07:00'),
    'monitor':False,
    'presets':{
        'Economia':dict(fps=15,width=320,height=240,delay=45,new=False),
        'Equilibrado':dict(fps=60,width=640,height=480,delay=25,new=False),
        'Máximo':dict(fps=120,width=1280,height=720,delay=15,new=False)},
    'override':{},'previous':None,'automatic':None
}


def validate(section,raw):
    result = {}
    template = DEFAULTS['presets']['Economia'] if section=='preset' else DEFAULTS[section]
    for key,default in template.items():
        value=raw[key]
        if type(default) is int:
            value=int(value)
            lo,hi={'fps':(1,9999),'width':(160,1920),'height':(120,1080),
                   'delay':(10,3600),'margin':(0,200)}.get(key,(0,100))
            if not lo<=value<=hi:raise ValueError()
        if type(value)!=type(default):raise ValueError()
        if key=='mode' and value not in MODES:raise ValueError()
        if key in ('start','end') and not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d',value):raise ValueError()
        result[key]=value
    if section=='rules' and result['schedule'] and result['start']==result['end']:raise ValueError()
    return result


def valid_override(value):
    if not value:return {}
    name=value['name']
    if not isinstance(name,str) or not name.strip() or len(name)>32:raise ValueError()
    return dict(validate('preset',value),name=name)


def snapshot(value):
    if value is None:return None
    fps=value['fps']
    if fps is not None and (type(fps)!=int or not 1<=fps<=9999):raise ValueError()
    if type(value['new'])!=bool:raise ValueError()
    return dict(fps=fps,new=value['new'],override=valid_override(value['override']))


class Modes:
    def __init__(self,root,app):
        self.app=app
        self.path=Path(root)/'desktop-modes.json'
        self.data=deepcopy(DEFAULTS)
        raw=load(self.path)
        if raw:
            try:
                presets={name:validate('preset',v) for name,v in raw['presets'].items()
                         if name.strip() and len(name)<=32}
                self.data.update(layout=validate('layout',raw['layout']),rules=validate('rules',raw['rules']),
                                 monitor=raw['monitor'] is True,presets={**self.data['presets'],**presets},
                                 override=valid_override(raw['override']),previous=snapshot(raw['previous']),
                                 automatic=snapshot(raw['automatic']))
            except (TypeError,ValueError,KeyError,AttributeError,OverflowError):pass

    def save(self,**changes):
        data={**self.data,**changes}
        write(self.path,data)
        self.data=data

    def current(self):
        fps=self.app.GLOBAL_FPS.data
        return dict(fps=fps['value'] if fps['enabled'] else None,
                    new=self.app.HB.c['new'],override=self.data['override'])

    def target(self,name,auto=False):
        preset=dict(self.data['presets'][name],name=name)
        if auto:preset['new']=self.app.HB.c['new']
        return dict(fps=preset['fps'],new=preset['new'],override=preset)

    def set_external(self,state):
        limit=self.app.GLOBAL_FPS
        if state['fps']!=self.current()['fps']:
            if state['fps'] is None:limit.restore()
            else:limit.apply(str(state['fps']))
        if state['new']!=self.app.HB.c['new']:
            self.app.HB.configure({'new':state['new']})

    def apply(self,target,action,expected=None):
        target=snapshot(target)
        before=self.current()
        if not target or (expected is not None and before!=expected):raise ValueError()
        changes=dict(override=target['override'])
        if action=='enter':changes['automatic']=before
        elif action=='exit':changes['automatic']=None
        else:changes.update(previous=before,automatic=None)
        try:
            self.set_external(target)
            self.save(**changes)
        except Exception:
            self.set_external(before)
            raise
        return before,target

    def organize(self,mode=None):
        layout=self.data['layout']
        return arrange(self.app,layout,mode or layout['mode'],self.data['override'])

    def after_open(self):
        if self.data['layout']['auto']:
            try:self.organize()
            except Exception:self.app.record('Sistema','Organização automática indisponível')

