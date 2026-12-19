"""Isolated checks. No live account lookup or external requests."""
import csv
from datetime import datetime
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock,patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from features import account_tools as tools,account_sheet as sheet


class Tests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root=Path(t.name)
        self.cfg=tools.settings(self.root)
        self.data=dict(groups={'g':dict(name='Farm BR')},members={'12345':'g'},notes={})
        self.row=dict(username='Teste',userId=12345,status='Online',age=1,connected=8000,profile=dict(place=94876),saved=3)
        self.rows={'12345':self.row}

    def test_search(self):
        words,terms=tools.parse('Teste grupo:"Farm BR" favorita:sim status:conectada online>2h sem:apelido')
        self.assertEqual(words,'teste')
        def matches(terms):return tools.matches(terms,'12345',self.row,self.data,['12345'])
        self.assertTrue(matches(terms))
        self.assertFalse(matches(['ping>100']))
        self.row['ping']=122
        self.assertTrue(matches(['ping>100']))
        self.assertFalse(matches(['status:erro']))
        self.assertEqual(tools.parse('nome simples'),('nome simples',[]))

    def test_attention(self):
        r=self.row
        self.assertIsNone(tools.reason(r,set(),None))
        self.assertIsNone(tools.reason(dict(r,age=999,status='Desconectada',rejoin=True,connected=None),set(),None))
        self.assertEqual(tools.reason(r,set(),dict(saved=3,invalid=True))[1],'Reautenticar')
        self.assertIsNone(tools.reason(r,set(),dict(saved=1,invalid=True)))
        self.assertIn('Heartbeat',tools.reason(r,{12345},None)[0])
        self.assertIn('Conflito',tools.reason(dict(r,block=dict(conflictUserId=7)),set(),None)[0])
        self.assertIn('sinal',tools.reason(dict(r,age=200,rejoin=True,connected=None),set(),None)[0])
        self.assertEqual(tools.reason(dict(r,errorCode=277,attempts=2),set(),None)[1],'Reconectar')

    def test_audit(self):
        self.rows['77']=dict(self.row,userId=77,profile={})
        findings=dict(tools.audit(self.rows,self.data,{'77':10,'12345':0},31*86400))
        self.assertEqual(len(findings['77']),6)
        self.assertFalse(any('30 dias' in f for f in findings['12345']))

    def test_destination(self):
        import accounts
        from threading import RLock
        app=SimpleNamespace(LOCK=RLock(),accounts=accounts,BUSY=False,REJOIN={},HB=None,PROFILES=self.root/'profiles.json')
        original={'12345':{'fps':14},'8':{'place':77}}
        accounts.write(app.PROFILES,original)
        with patch.object(accounts,'accounts',return_value=[self.row]):
            tools.update_destination(app,'12345',None,66)
            self.assertEqual(accounts.read(app.PROFILES,{})['12345'],dict(place=66,fps=14))
            with self.assertRaises(ValueError):tools.update_destination(app,'12345',32,44)
            app.BUSY=True
            with self.assertRaises(ValueError):tools.update_destination(app,'12345',66,None)
            app.BUSY=False
            app.REJOIN[12345]={}
            with self.assertRaises(ValueError):tools.update_destination(app,'12345',66,None)
            app.REJOIN.clear()
            tools.update_destination(app,'12345',66,None)
            self.assertEqual(accounts.read(app.PROFILES,{}),original)

    def test_stale_check(self):
        h=Mock(locked=False)
        h.engine.closed=False
        h.ui.rows=self.rows
        c=tools.Checks(h,self.cfg,Mock(),Mock())
        c.begin(self.rows)
        done=h.work.call_args.args[1]
        self.row['saved']=4
        done('invalid')
        self.assertFalse(self.cfg['sessions'])
        self.assertFalse(c.running)
        self.assertGreater(c.next,0)

    def test_schedule(self):
        h=Mock(locked=False)
        c=tools.Checks(h,self.cfg,Mock(),Mock())
        c.begin=Mock()
        c.schedule(self.rows)
        c.begin.assert_not_called()
        self.cfg.update(periodic=True,clock='09:00')
        c.schedule(self.rows,datetime(2026,1,1,8,59))
        c.schedule(self.rows,datetime(2026,1,1,9,0))
        c.schedule(self.rows,datetime(2026,1,1,9,5))
        c.begin.assert_called_once()

    def test_identity(self):
        import accounts
        with patch.object(accounts,'load_session',return_value=(self.row,{'cookie':'fixture'})),patch.object(accounts,'request_roblox') as req:
            for code,want in [(200,'valid'),(401,'invalid'),(403,'unknown'),(429,'limited'),(500,'unknown')]:
                req.return_value=(code,{},b'{"id":12345}')
                self.assertEqual(accounts.linked_status(12345,'Teste',3),want)
                self.assertEqual(req.call_args.args[0],'identity')
            req.side_effect=TimeoutError()
            self.assertEqual(accounts.linked_status(12345,'Teste',3),'unknown')

    def test_roundtrip(self):
        for ext in ('csv','txt'):
            path=self.root/('list.'+ext)
            refs={}
            self.data['notes']['12345']=dict(alias='=sum(9)',note='token fictício',color='#ABCDEF')
            self.row.update(session='NEVER',cookie='NEVER',jobId='NEVER')
            sheet.export(path,self.rows,self.data,refs,True)
            text=path.read_text(encoding='utf-8-sig')
            for value in ('Teste','12345','94876','NEVER','fictício'):self.assertNotIn(value,text)
            self.assertIn("'=sum",text)
            self.assertFalse(sheet.preview(path,self.rows,self.data,refs)[1])
            path.write_text(text.replace("'=sum(9)",'Amigo').replace('Farm BR','Grupo B'),encoding='utf8')
            new,changes=sheet.preview(path,self.rows,self.data,refs)
            self.assertEqual(changes,[('12345',['apelido','grupo'])])
            self.assertEqual(new['notes']['12345']['note'],'token fictício')
            self.assertEqual(self.data['notes']['12345']['alias'],'=sum(9)')
            with self.assertRaises(ValueError):sheet.preview(path,self.rows,self.data,{})
            path.write_text(text+text.splitlines()[-1]+'\n',encoding='utf8')
            with self.assertRaises(ValueError):sheet.preview(path,self.rows,self.data,refs)

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp,patch.dict(os.environ,{'LOCALAPPDATA':tmp}):
        unittest.main()
