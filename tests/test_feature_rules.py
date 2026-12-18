"""In-memory checks for the optional watch policy and backup schema."""
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from features.engine import Engine
from features import backup, groups, library, notes, internet

class Rules(unittest.TestCase):
    def setUp(self):
        self.engine=Engine.__new__(Engine)
        self.engine.app=SimpleNamespace(STATUS={},windows=SimpleNamespace(same_process=lambda *a:False))
        self.engine.signal=Mock()
        self.engine.on=lambda key:True
        self.engine.delayed={}
        self.engine.signals={}
        self.policy=dict(attempts=0,max_attempts=3,next=0)

    def decide(self,t):
        return self.engine.decision(1,self.policy,None,(1,2),t)

    def test_disabled(self):
        self.engine.on=lambda key:False
        self.assertIsNone(self.decide(1))
        self.engine.signal.assert_not_called()

    def test_expired(self):
        self.engine.app.STATUS[1]='Sessão expirada'
        for t in [0,20,400]:
            self.assertFalse(self.decide(t))
            self.assertEqual(self.engine.app.STATUS[1],'Reautenticar')

    def test_resume(self):
        link=internet.Link()
        for t,ok in enumerate((False,False,True,True)):
            link.result(ok,t,{1:self.policy})
        self.assertFalse(self.decide(3))
        self.assertTrue(self.decide(14))
        self.assertEqual(self.policy['attempts'],0)

    def test_limit(self):
        self.policy.update(attempts=3)
        for signal in ['kicked','server shutdown','server is full','']:
            self.engine.signals[1]=signal
            self.assertFalse(self.decide(10))
            self.assertFalse(self.decide(200))
            self.assertEqual(self.policy['attempts'],3)

    def test_metadata(self):
        data={'groups':{},'members':{},'notes':{},'library':{}}
        groups.assign(data,groups.save(data,'Time','#114455'),[5])
        notes.save(data['notes'],5,'Exemplo','Nota')
        library.save(data['library'],123)
        backup.validate(backup.sanitize(data))
        data['notes']['5']['color']='invalid'
        with self.assertRaises(ValueError):backup.validate(data)
        with self.assertRaises(ValueError):backup.validate({'ui':{'columns':{}}})

if __name__=='__main__':unittest.main()
