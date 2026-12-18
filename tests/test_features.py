import unittest,sys,tempfile,time,os,datetime,json,io
from pathlib import Path
from unittest.mock import patch,MagicMock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from features import (NAMES,storage,causes,internet,recovery,backup,privacy,groups,notes,library,schedule,
                      undo,stats,reports,resources,support,logs,notifications,outage,daily,alerts,avatars,games,network)

class Cases(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.store=storage.Store(self.root)

    def test_storage(self):
        s=self.store
        self.assertEqual(24,len(NAMES))
        self.assertEqual([k for k in NAMES if s.on(k)],['avatars'])
        s.set('schedule',True)
        self.assertTrue(s.on('library') and s.on('groups'))
        s.save()
        s.set('groups',False)
        self.assertFalse(s.on('schedule'))
        s.save()
        s.path.write_text('invalid')
        self.assertTrue(storage.Store(self.root).on('groups'))

    def test_link(self):
        link=internet.Link()
        profiles={1:{'next':120},2:{'next':120}}
        self.assertIsNone(link.result(False,90,profiles))
        self.assertTrue(link.result(False,100,profiles))
        self.assertIsNone(link.result(True,150,profiles))
        self.assertTrue(link.offline)
        link.result(True,160,profiles)
        self.assertFalse(link.offline)
        self.assertGreaterEqual(profiles[1]['next'],185)
        self.assertGreater(profiles[2]['next'],profiles[1]['next'])
        with patch('socket.create_connection',side_effect=[OSError(),MagicMock()]):self.assertTrue(internet.check())

    def test_causes(self):
        for row,expected in [({'offline':1},'internet'),({'status':'expulso'},'kick'),({'status':'servidor cheio'},'servidor cheio'),
                ({'logSignal':'server shutdown'},'servidor encerrado'),({'processClosed':True},'processo fechado'),
                ({'sessionExpired':True},'sessão expirada'),({},'sem Heartbeat'),({'age':0},'desconhecida')]:
            self.assertEqual(causes.classify(row)[0],expected)
            self.assertIsNone(causes.strategy(expected,1,1))
        self.assertEqual(causes.strategy('kick',1,4),60)
        self.assertIsNone(causes.strategy('kick',3,10))
        self.assertIsNone(causes.strategy('sessão expirada',0,2))

    def test_snapshot(self):
        path=self.root/'snapshot.json'
        recovery.snapshot(path,[dict(userId=1,rejoin=True,connected=30,secret='sensitive')],[1])
        self.assertEqual(recovery.pending(path)['active'],[1])
        self.assertNotIn('sensitive',path.read_text())
        self.assertIsNone(recovery.pending(path,time.time()+90000))
        recovery.snapshot(path,[],[],True)
        self.assertIsNone(recovery.pending(path))

    def test_backup(self):
        path=self.root/'test.skrbackup'
        sample={'ui':{'theme':'pink','secret':'hidden'},'profiles':{'1':{'place':12,'other':'hidden'}}}
        backup.export(path,'abc-12345',sample)
        actual=backup.read(path,'abc-12345')
        self.assertEqual(actual,{'ui':{'theme':'pink'},'profiles':{'1':{'place':12}}})
        with self.assertRaises(ValueError):backup.read(path,'invalid1')
        path.write_bytes(path.read_bytes()[:-1]+bytes([path.read_bytes()[-1]^1]))
        with self.assertRaises(ValueError):backup.read(path,'abc-12345')

    def test_pin(self):
        pin=privacy.create('1234')
        self.assertTrue(privacy.verify(pin,'1234'))
        for i in range(5):self.assertFalse(privacy.verify(pin,'5678'))
        self.assertFalse(privacy.verify(pin,'1234'))
        with patch('time.time',return_value=time.time()+31):self.assertTrue(privacy.verify(pin,'1234'))
        self.assertNotIn('Teste',privacy.scrub('Teste 123456',[{'username':'Teste','userId':123456}]))

    def test_org(self):
        d=self.store.data
        group=groups.save(d,'Equipe','#123456')
        groups.assign(d,group,[5,6])
        self.assertEqual(d['members']['5'],group)
        groups.delete(d,group)
        self.assertFalse(d['members'])
        k=library.save(d['library'],'123','Jogo')
        self.assertEqual(library.choose(d['library'][k]),'123')
        with self.assertRaises(ValueError):library.save(d['library'],'abc')
        notes.save(d['notes'],5,'Nome','texto')
        self.assertTrue(notes.matches(d['notes']['5'],'texto'))

    def test_schedule(self):
        t=schedule.make('A','Abrir',[0],'08:00',[1],'',123,True)
        now=datetime.datetime(2026,12,14,8,0)
        self.assertTrue(schedule.collide(t,t))
        self.assertIsNone(schedule.due(t,now+datetime.timedelta(minutes=16),True))
        self.assertTrue(schedule.due(t,now+datetime.timedelta(minutes=15),True))
        t['last']=schedule.due(t,now)
        self.assertIsNone(schedule.due(t,now))

    def test_history(self):
        h=undo.History()
        for i in range(4):h.track({'n':i},str(i))
        for i in (2,1,0):self.assertEqual(h.move(False)[1]['n'],i)
        for i in (1,2,3):self.assertEqual(h.move(True)[1]['n'],i)

    def test_stats(self):
        db=stats.Stats(self.root/'stats.db')
        row=dict(userId=656565,rejoin=True,age=1)
        for t,age in [(10,1),(15,21),(20,1)]:db.observe([dict(row,age=age)],t)
        db.observe([],25)
        results=db.query(0,30)
        self.assertEqual(results[0]['quedas'],1)
        self.assertEqual(results[0]['disponibilidade'],66.67)
        self.assertNotIn('656565',daily.summary(results))
        for ext in ('csv','txt'):
            f=self.root/('r.'+ext)
            reports.export(f,results,['id','online'],True,'teste')
            self.assertNotIn('656565',f.read_text(encoding='utf-8-sig'))
        db.path.unlink()
        self.assertEqual(db.query(0,30),[])

    def test_metrics(self):
        s=resources.Sampler()
        with patch.object(resources,'psutil') as ps:
            ps.Process.return_value.memory_info.return_value.rss=500*1048576
            ps.Process.return_value.cpu_percent.return_value=2
            ps.cpu_count.return_value=1
            with patch('time.monotonic',side_effect=[1,62,63]):
                self.assertFalse(s.sample(1,(1,0),lambda *_:True,100,0))
                self.assertTrue(s.sample(1,(1,0),lambda *_:True,100,0))
                self.assertFalse(s.sample(1,(1,0),lambda *_:True,100,0))

    def test_support(self):
        files=support.build(self.store,[dict(username='TestUser',userId=123456)],['cookie secret','token abc','https://example.com/webhook','TestUser 123456'],'0.1',[])
        for word in ['secret','abc','webhook','TestUser','123456']:self.assertNotIn(word,files['eventos.txt'])
        support.save(self.root/'test.zip',files)

    def test_logs(self):
        log=logs.configure(self.root,{'logMB':1,'logCount':2})
        try:
            for i in range(4):log.info('a'*600000)
            self.assertEqual(len(list(self.root.glob('events.log*'))),2)
        finally:
            for h in log.handlers[:]:h.close();log.removeHandler(h)

    def test_notifications(self):
        rows=[]
        for i in range(10):notifications.append(rows,'Erro',1,'Exemplo',now=i)
        self.assertEqual(rows[0]['count'],10)
        self.assertTrue(notifications.quiet({'from':'23:00','to':'07:00'},datetime.datetime(2026,1,1,1,30)))
        out=outage.Outage()
        pool=[dict(userId=i,age=1,rejoin=True) for i in range(8)]
        out.observe(pool,False,{},0)
        for row in pool[:4]:row['age']=100
        self.assertIn('massa',out.observe(pool,False,{},20))
        self.assertFalse(out.observe(pool,True,{},30))

    def test_public_media(self):
        from PIL import Image
        img=io.BytesIO()
        Image.new('RGB',(60,60)).save(img,'PNG')
        with patch.object(avatars,'get',side_effect=[{'data':[{'targetId':1,'state':'Completed','imageUrl':'unused'}]},img.getvalue()]) as net:
            self.assertEqual(avatars.batch(self.root,[1])[1][0].size,(150,150))
            avatars.batch(self.root,[1])
            self.assertEqual(net.call_count,2)
        with patch.object(games,'get',side_effect=[{'universeId':2},{'data':[{'name':'Example'}]},{'data':[{'imageUrl':'unused'}]},img.getvalue()]):
            self.assertEqual(games.game(self.root,1)[0],'Example')
        with patch.object(games,'get',side_effect=OSError()):
            self.assertEqual(games.game(self.root,3)[0],'Place 3')
        self.assertEqual(network.retry_delay(type('Rate',(),{'headers':{'Retry-After':'7'}}),0),7)

if __name__=='__main__':unittest.main()
