import unittest,time
from unittest.mock import patch
from heartbeat_simulator import fixture,simulate,post
from heartbeat.health import *

def beat(uid=1,**opts):return dict(userId=uid,session='a',placeId=5,**opts)
class States(unittest.TestCase):
    def test_clock(self):
        c=DEFAULT
        s=Signal(0)
        self.assertEqual(s.evaluate(119,c),WAIT)
        self.assertEqual(s.evaluate(120,c),LOST)
        for t,expected in [(121,LOST),(126,OK),(137,LATE),(146,LOST)]:
            if t<=126:s.receive(t,beat(),c)
            self.assertEqual(s.evaluate(t,c),expected)
        self.assertEqual(s.drops,2)
        self.assertEqual(s.recovery,6)

    def test_jitter(self):
        s=Signal(0)
        for i,t in enumerate([0,11,22]):s.receive(t,beat(seq=i),DEFAULT)
        self.assertEqual(s.state,BAD)
        self.assertFalse(s.receive(23,beat(seq=2),DEFAULT))
        self.assertFalse(s.receive(24,beat(seq=1),DEFAULT))
        s.receive(27,beat(seq=5),DEFAULT)
        self.assertEqual(s.loss(),40)
        s.receive(32,beat(),DEFAULT)
        self.assertIsNone(s.loss())

    def test_pause(self):
        s=Signal(0)
        s.receive(0,beat(),DEFAULT)
        self.assertEqual(s.evaluate(3,DEFAULT,True),PAUSE)
        self.assertEqual(s.summary(200)['age'],3)
        self.assertNotEqual(s.evaluate(200,DEFAULT),LOST)
        self.assertNotEqual(s.evaluate(259,DEFAULT),LOST)
        self.assertEqual(s.evaluate(260,DEFAULT),LOST)

    def test_adaptive(self):
        s=Signal(0)
        c=settings(dict(adaptive=True))
        for i in range(100):s.receive(i*8,beat(),c)
        self.assertEqual(s.interval(c),8)
        self.assertEqual(len(s.timeline),60)
        s.receive(800,beat(interval=12),c)
        self.assertEqual(s.interval(c),12)
        self.assertEqual(settings({'factor':-1,'new':1}),DEFAULT)

    def test_service(self):
        with fixture(100) as a:
            h=a.HB
            self.assertFalse(h.c['new'])
            from ui_refinement import semantic_state,status_text
            a.STATUS[1]='Monitoramento restaurado · aguardando novo heartbeat'
            for modern in (False,True):
                h.c['new']=modern
                h.signals[1].start-=180
                h.tick()
                row=a.public_state()['accounts'][0]
                self.assertEqual(semantic_state(row),'offline')
                self.assertIn('Desconectada',status_text(row))
                self.assertEqual(h.snapshot()['rows']['1']['state'],IDLE)
                a.STATUS[1]='Abrindo'
                self.assertEqual(semantic_state(a.public_state()['accounts'][0]),'loading')
                a.STATUS[1]='Monitoramento restaurado · aguardando novo heartbeat'
            h.c['new']=False
            a.STARTUP_CANCEL.set()
            with patch.object(a.MONITOR_STOP,'wait',side_effect=[False,True]),patch.object(a,'watch_once') as tick:
                a.watch()
                tick.assert_called_once()
            a.STARTUP_CANCEL.clear()
            self.assertEqual(post(a,beat(),mime='application/x-www-form-urlencoded')[0],200)
            from pathlib import Path
            import os
            folder=Path(os.environ['LOCALAPPDATA'])/'Roblox'
            assert a.GLOBAL_FPS.folder==folder
            folder.mkdir()
            (folder/'GlobalBasicSettings_13.xml').write_bytes(b'<Properties><int name="FramerateCap">999</int></Properties>')
            a.GLOBAL_FPS.apply(20)
            h.profiles.update({'90':{'fps':120},'91':{'fps':10}})
            self.assertEqual(post(a,beat(90))[1]['fps'],20)
            self.assertEqual(post(a,beat(91))[1]['fps'],10)
            a.GLOBAL_FPS.restore()
            self.assertEqual(post(a,beat(90))[1]['fps'],120)
            self.assertEqual(post(a,beat(2,seq=2))[0],200)
            self.assertEqual(post(a,beat(2,seq=1))[0],409)
            for obj in [b'x',b'x'*4097,{},beat(seq=-1),beat(interval=0),beat(jobId='invalid!')]:
                self.assertEqual(post(a,obj)[0],400)
            self.assertEqual(post(a,beat(),mime='image/png')[0],400)
            self.assertEqual(post(a,beat(101))[0],404)
            self.assertEqual(post(a,beat(),key='wrong')[0],401)
            self.assertEqual([post(a,beat(3))[0] for _ in range(6)],[200]*5+[429])
            h.pair(4,'generate')
            token=h.pair(4,'show')
            self.assertTrue(token)
            self.assertEqual(post(a,beat(4),'invalid')[0],401)
            self.assertEqual(post(a,beat(4),token)[0],200)
            self.assertNotIn(token,str(h.snapshot()))
            self.assertNotIn(token,h.keys.read_text())
            h.pair(4,'disable')
            with a.heartbeat_service.bind(a.PORT,a.Handler) as other:
                self.assertNotEqual(a.PORT,other.server_port)
            h.test()
            with a.heartbeat_service.guard(a.accounts.ROOT):
                with self.assertRaises(OSError):a.heartbeat_service.guard(a.accounts.ROOT)
            h.service.restart()
            time.sleep(.3)
            h.test()
            h.configure({'new':True})
            h.rate.clear()
            for n in (1,10,100):
                simulate(a,n,3,.25,0,0,False)
                h.rate.clear()
            self.assertEqual(len(h.snapshot()['rows']),100)
            h.pause(1,True)
            last=a.LIVE[1]['received']
            post(a,beat())
            self.assertEqual(a.LIVE[1]['received'],last)
            h.pause(1,False)
            h.forget(100)
            self.assertEqual(post(a,beat(100))[0],404)
            uid=5
            p=a.REJOIN[uid]=dict(place=5,delay=20,max_attempts=3,attempts=0,next=0)
            a.BINDINGS[uid]=(5,1)
            with patch.object(a,'start_job') as launch,patch.object(a.windows,'same_process',return_value=True) as alive:
                # Even an old signal cannot trigger during the wake window.
                s=h.signals[uid]
                a.LIVE[uid]['received']=s.last=time.monotonic()-80
                h.last_tick-=500
                a.watch_once()
                launch.assert_not_called()
                h.safe=s.safe=0
                a.watch_once()
                launch.assert_not_called()
                self.assertEqual(p['attempts'],0)
                alive.return_value=False
                post(a,beat(uid,jobId='00000000-0000-0000-0000-000000000001'))
                a.watch_once()
                launch.assert_not_called()
                post(a,beat(uid,jobId='00000000-0000-0000-0000-000000000002'))
                a.watch_once()
                launch.assert_not_called()
                a.LIVE[uid]['received']=s.last=time.monotonic()-80
                a.watch_once()
                launch.assert_called_once()
                self.assertEqual(p['attempts'],1)
            # Simulate a signal returning after admission, just before dispatch.
            p.update(attempts=0,next=0)
            a.BINDINGS.clear()
            refused=[]
            def pending_open(*args,**kwargs):
                self.assertEqual(h.accept(beat(uid))[0],200)
                refused.append(not kwargs['before_open']())
                raise a.accounts.LaunchCancelled('fixture')
            with patch.object(a.accounts,'launch',pending_open),patch.object(a.windows,'running',return_value=set()):
                s.confirm_at=0
                a.watch_once()
                until=time.monotonic()+3
                while a.BUSY and time.monotonic()<until:time.sleep(.01)
                self.assertEqual(refused,[True])
                self.assertEqual(p['attempts'],0)
            h.pair(9,'generate')
            h.flush()
            reloaded=a.heartbeat_monitor.Monitor(a)
            try:
                self.assertTrue(reloaded.c['new'])
                self.assertEqual(reloaded.signals[1].state,WAIT)
                self.assertIn('2',reloaded.seen)
                self.assertTrue(reloaded.pair(9,'show')==h.pair(9,'show'))
                self.assertNotIn(h.pair(9,'show'),h.history.read_text())
                self.assertNotIn(h.pair(9,'show'),a.HISTORY.read_text())
            finally:reloaded.close()
            with patch.object(h.service.server,'serve_forever',side_effect=OSError('fixture')):
                h.service.restart()
                time.sleep(.2)
            deadline=time.monotonic()+4
            while not h.service.running and time.monotonic()<deadline:time.sleep(.1)
            h.test()
            self.assertGreater(h.safe,time.monotonic())

    def test_switch_and_suspend(self):
        c=DEFAULT
        s=Signal(0)
        for i,job in enumerate(['one','two','one']):s.receive(i*5,beat(jobId=job),c)
        self.assertTrue(s.conflict)
        s.evaluate(50,c)
        self.assertFalse(s.allowed(51,c,False))
        s.conflict=False
        self.assertFalse(s.allowed(52,c,True))
        self.assertFalse(s.allowed(61,c,None))
        self.assertTrue(s.allowed(62,c,None))
        s.receive(63,beat(),c)
        self.assertFalse(s.allowed(63,c,False))

    def test_mixed_clients(self):
        s=Signal(0)
        s.receive(0,beat(seq=10),DEFAULT)
        self.assertTrue(s.receive(1,beat(),DEFAULT))
        self.assertIsNone(s.loss())
        self.assertFalse(s.receive(2,beat(seq=9),DEFAULT))
        self.assertTrue(s.receive(3,dict(beat(seq=1),session='new'),DEFAULT))
        self.assertFalse(s.receive(4,beat(seq=11),DEFAULT))
        self.assertEqual(s.last,3)
if __name__=='__main__':unittest.main()
