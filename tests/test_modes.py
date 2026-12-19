"""No live accounts, windows, or Roblox files."""
import sys
import tempfile
import unittest
from pathlib import Path
from threading import RLock
from types import SimpleNamespace
from unittest.mock import Mock,patch
from contextlib import nullcontext
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from features import window_layout as layout
from features.presets import Modes,validate,DEFAULTS
from features.system_monitor import Rules
from features.global_fps import Limiter
from features.undo import History

XML=b'<roblox><Properties><int name="FramerateCap">90</int></Properties></roblox>'


class ModesTest(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        folder=self.root/'Roblox'
        folder.mkdir()
        self.xml=folder/'GlobalBasicSettings_13.xml'
        self.xml.write_bytes(XML)
        hb=SimpleNamespace(c={'new':True})
        hb.configure=hb.c.update
        self.app=SimpleNamespace(HB=hb,GLOBAL_FPS=Limiter(self.root,folder,Mock()))
        self.model=Modes(self.root,self.app)

    def test_roundtrip(self):
        m=self.model
        before=m.current()
        old,new=m.apply(m.target('Máximo'),'manual')
        self.assertEqual(old,before)
        self.assertFalse(self.app.HB.c['new'])
        self.assertIn(b'120',self.xml.read_bytes())
        m=Modes(self.root,self.app)
        self.assertEqual(m.current(),new)
        m.apply(m.data['previous'],'manual')
        self.assertEqual(m.current(),before)
        self.assertEqual(self.xml.read_bytes(),XML)

    def test_auto(self):
        m=self.model
        m.apply(m.target('Equilibrado'),'manual')
        self.app.HB.c['new']=True
        before=m.current()
        m.apply(m.target('Economia',True),'enter')
        self.assertTrue(self.app.HB.c['new'])
        self.assertIn(b'15',self.xml.read_bytes())
        m=Modes(self.root,self.app)
        m.apply(m.data['automatic'],'exit')
        self.assertEqual(m.current(),before)
        self.assertIsNone(m.data['automatic'])
        self.assertIn(b'60',self.xml.read_bytes())

    def test_failure(self):
        with patch.object(self.model,'save',side_effect=OSError):
            with self.assertRaises(OSError):self.model.apply(self.model.target('Economia'),'manual')
        self.assertEqual(self.xml.read_bytes(),XML)
        self.assertTrue(self.app.HB.c['new'])
        self.assertFalse(self.model.data['override'])

    def test_validation(self):
        with self.assertRaises(ValueError):validate('rules',dict(DEFAULTS['rules'],start='25:00'))
        with self.assertRaises(ValueError):validate('preset',dict(DEFAULTS['presets']['Economia'],delay=0))
        self.assertFalse(self.model.data['monitor'])
        self.assertFalse(self.model.data['layout']['auto'])
        self.assertFalse(self.model.path.exists())

    def test_history(self):
        hist=History()
        hist.track({'name':'A'},'Start')
        hist.mode(*self.model.apply(self.model.target('Máximo'),'manual'))
        hist.track({'name':'B'},'Edit')
        self.assertEqual(hist.move(False)[1],{'name':'A'})
        self.assertEqual(hist.move(False)[0],'@mode')
        self.assertEqual(hist.move(True)[0],'@mode')
        self.assertEqual(hist.move(True)[1],{'name':'B'})

    def test_conditions(self):
        rules=Rules()
        cfg=dict(DEFAULTS['rules'],cpu=80,ram=80,battery=True,schedule=True)
        for key in ('cpu','ram'):
            for sec in range(0,60,5):
                self.assertFalse(rules.active(cfg,{key:81},sec,'12:00'))
            self.assertTrue(rules.active(cfg,{key:81},60,'12:00'))
            self.assertFalse(rules.active(cfg,{key:50},65,'12:00'))
        self.assertTrue(rules.active(cfg,{'battery':True},70,'12:00'))
        self.assertTrue(rules.active(cfg,{'battery':False},75,'22:00'))
        self.assertTrue(rules.active(cfg,{},80,'06:59'))
        self.assertFalse(rules.active(cfg,{},85,'07:00'))
        self.assertFalse(rules.active(cfg,{'cpu':90},100,'12:00'))
        self.assertFalse(rules.active(cfg,{'cpu':90},200,'12:00'))

    def test_layouts(self):
        for dpi,rect in [(96,(0,0,1920,1040)),(144,(-2560,-300,0,1100)),(192,(1920,0,5760,2100))]:
            for count in (1,6,20):
                for mode in layout.MODES:
                    boxes=layout.positions(rect,[(320,240)]*count,mode,8,dpi)
                    self.assertEqual(len(set(boxes)),count)
                    for i,(x,y,w,h) in enumerate(boxes):
                        self.assertTrue(rect[0]<=x<x+w<=rect[2] and rect[1]<=y<y+h<=rect[3])
                        if count==1:self.assertEqual(w,320*dpi//96)
                        if mode!=layout.MODES[1]:
                            for a,b,c,d in boxes[:i]:
                                self.assertTrue(x>=a+c or y>=b+d or x+w<=a or y+h<=b)

    def test_window_dispatch(self):
        screens={'B':((-1920,0,0,1080),(-1920,0,0,1040),144,True)}
        app=self.app
        app.LOCK=RLock()
        app.SETTINGS=app.PROFILES=None
        app.accounts=Mock()
        app.accounts.read.return_value={}
        app.windows=Mock()
        user=Mock()
        user.GetWindow.return_value=0
        user.IsWindowVisible.return_value=True
        user.IsIconic.return_value=user.IsZoomed.return_value=False
        user.GetWindowThreadProcessId.side_effect=lambda hwnd,pid:setattr(pid._obj,'value',hwnd)
        with patch.object(layout,'screen',return_value=nullcontext(user)),patch.object(layout,'displays',return_value=screens):
            for count in (1,6,20):
                app.BINDINGS={i:(i,50) for i in range(1,count+2)}
                app.windows.running.return_value=set(app.BINDINGS)
                app.windows.process_stamp.side_effect=lambda pid:50 if pid<=count else 51
                user.EnumWindows.side_effect=lambda visit,_:[visit(i,0) for i in range(1,count+3)]
                for mode in (*layout.MODES,layout.MINIMIZE,layout.RESTORE):
                    self.assertEqual(self.model.organize(mode),count)
                app.windows.close_bound.assert_not_called()

if __name__=='__main__':unittest.main()
