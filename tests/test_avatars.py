"""Public avatar tests. No live Roblox requests or real profile directories."""
import io
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch, Mock
from urllib.error import HTTPError
from PIL import Image

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from features import avatars
from features.media import Media
from features.storage import Store


class AvatarTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        buf=io.BytesIO()
        Image.new('RGBA',(20,20),(40,50,60,128)).save(buf,'PNG')
        self.png=buf.getvalue()
        self.done={'data':[dict(targetId=1,state='Completed',imageUrl='https://tr.rbxcdn.com/test')]}

    def test_disk_and_alpha(self):
        with patch.object(avatars,'get',side_effect=[self.done,self.png]*3) as net:
            face=avatars.batch(self.root,[1,1])[1][0]
            self.assertEqual(face.getpixel((0,0))[3],0)
            self.assertEqual(face.getpixel((75,75))[3],128)
            body=avatars.batch(self.root,[1],True)[1][0]
            self.assertEqual(body.size,(420,420))
            self.assertEqual(body.getpixel((0,0))[3],128)
            self.assertIn('avatar-headshot?',net.call_args_list[0].args[0])
            self.assertIn('/avatar?',net.call_args_list[2].args[0])
            avatars.batch(self.root,[1])
            self.assertEqual(net.call_count,4)
            os.utime(self.root/'cache/avatars/1-150.png',(1,1))
            avatars.batch(self.root,[1])
            self.assertEqual(net.call_count,6)
            avatars.clear(self.root)
            self.assertFalse(list(self.root.rglob('*.png')))

    def test_states_and_batch(self):
        data=[dict(targetId=i,state=s,imageUrl='unused') for i,s in enumerate(['Pending','Blocked','Error',None],1)]
        with patch.object(avatars,'get',return_value={'data':data}) as net:
            result=avatars.batch(self.root,range(1,111))
            self.assertEqual(len(result),100)
            self.assertEqual(result[1],('Pending',4))
            for i in (2,3,4):self.assertGreaterEqual(result[i][1],300)
            self.assertEqual(net.call_count,1)

    def test_offline_and_cancel(self):
        with patch.object(avatars,'get',side_effect=TimeoutError) as net:
            self.assertEqual(avatars.batch(self.root,[1])[1][0],'Error')
            self.assertEqual(avatars.batch(self.root,[1],cancelled=lambda:True),{})
            with patch.object(avatars,'Image',None):
                self.assertEqual(avatars.batch(self.root,[1])[1][0],'Error')
            self.assertEqual(net.call_count,1)

    def test_rate_limit(self):
        with patch.object(avatars,'build_opener') as opener, patch.object(avatars,'_resume',0), patch.object(avatars,'_failures',0):
            opener.return_value.open.side_effect=HTTPError('test',429,'busy',{'Retry-After':'37'},None)
            self.assertGreater(avatars.batch(self.root,[1])[1][1],36)
            self.assertEqual(avatars.batch(self.root,[2])[2][0],'Limited')
            self.assertEqual(opener.return_value.open.call_count,1)
            with self.assertRaises(ValueError):avatars.get('https://example.org/test',raw=True)

    def test_pending_limit_and_privacy(self):
        h=Mock(hidden_data=False,locked=False)
        h.on.return_value=True
        h.work=lambda job,finish,*args:finish(job())
        media=Media(h)
        media.targets[False]={1}
        # Test scheduling independently of optional Pillow/Tk bindings.
        with patch('features.media.ImageTk',object()), patch.object(avatars,'batch',return_value={1:('Pending',4)}) as batch, patch('features.media.time.monotonic') as clock:
            for now in (10,14,18,22):
                clock.return_value=now
                media.load(False,now)
                self.assertEqual(media.deadlines[False,1],now+(900 if now==22 else 4))
                media.load(False,now+1)
            self.assertEqual(batch.call_count,4)
            h.hidden_data=True
            media.faces[False,1]=object()
            self.assertFalse(media.draw(None,1,0,0,30))
            media.faces.clear()
            h.hidden_data=False
        self.assertFalse(media.draw(None,1,0,0,30))
        media.faces[False,1]=object()
        media.deadlines[False,1]=float('inf')
        h.hidden_data=True
        self.assertFalse(media.draw(None,1,0,0,30))
        h.hidden_data=False
        h.on.return_value=False
        self.assertFalse(media.draw(None,1,0,0,30))

    def test_saved_preference(self):
        store=Store(self.root)
        self.assertTrue(store.on('avatars'))
        store.set('avatars',False)
        store.save()
        self.assertFalse(Store(self.root).on('avatars'))

if __name__=='__main__':
    unittest.main()
