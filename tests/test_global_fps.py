import codecs
import os
import stat
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from features import global_fps as fps

XML = '<roblox>\r\n<Item class="UserGameSettings"><Properties>\r\n  <string name="x">ação 999</string>\r\n  <int name="FramerateCap">999</int>\r\n</Properties></Item></roblox>'
RAW=XML.encode()

class Cases(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.folder=self.root/'Roblox'
        self.folder.mkdir()
        self.file=self.folder/'GlobalBasicSettings_13.xml'
        self.file.write_bytes(RAW)
        self.log=[]
        self.limit=self.make()

    def make(self):
        return fps.Limiter(self.root,self.folder,self.log.append)

    def test_validate(self):
        for value in ('', '0','-1','+1', '10.0','1 2','5e3','abc','10000','１２','60\n'):
            with self.assertRaises(ValueError):self.limit.apply(value)
        self.assertFalse(self.limit.data['enabled'])
        self.assertEqual(self.file.read_bytes(),RAW)
        for value in (1,9,10,20,60,240,999,9999):self.assertEqual(fps.number(str(value)),value)

    def test_exact_bytes(self):
        for encoding,bom in [('utf-8',b''),('utf-8',codecs.BOM_UTF8),('utf-16-le',codecs.BOM_UTF16_LE),('utf-16-be',codecs.BOM_UTF16_BE)]:
            for newline in ('\n','\r\n'):
                text=XML.replace('\r\n',newline)
                current,render=fps.document(bom+text.encode(encoding))
                self.assertEqual(current,'999')
                self.assertEqual(render(20),bom+text.replace('>999<','>20<').encode(encoding))

    def test_restore_new_session(self):
        self.limit.apply('20')
        self.limit.apply('60')
        self.assertEqual(self.file.read_bytes(),RAW.replace(b'>999<',b'>60<'))
        self.assertEqual(fps.backup_path(self.file).read_bytes(),RAW)
        self.assertEqual(self.limit.ceiling(120),60)
        self.assertEqual(self.limit.ceiling(10),10)
        self.assertIsNone(self.limit.ceiling(None))
        reopened=self.make()
        self.assertTrue(reopened.data['enabled'])
        self.file.write_bytes(self.file.read_bytes().replace(b'999',b'777'))
        reopened.restore()
        self.assertEqual(self.file.read_bytes(),RAW.replace(b' 999',b' 777'))
        self.assertFalse(self.make().data['enabled'])
        self.assertEqual(reopened.ceiling(120),120)
        self.file.write_bytes(RAW.replace(b'>999<',b'>222<'))
        reopened.apply(120)
        reopened.restore()
        self.assertEqual(fps.document(self.file.read_bytes())[0],'222')
        self.assertEqual(fps.backup_path(self.file).read_bytes(),RAW)

    def test_missing_property(self):
        for raw in (RAW.replace(b'  <int name="FramerateCap">999</int>\r\n',b''),b'<Properties></Properties>'):
            self.file.write_bytes(raw)
            self.limit.apply(20)
            self.assertEqual(self.limit.status()['current'],'20')
            self.limit.restore()
            self.assertEqual(self.file.read_bytes(),raw)

    def test_bad_files(self):
        for raw in (b'',b'<bad>',b'<x/>',RAW.replace(b'</Properties>',b'<int name="FramerateCap">99</int></Properties>'),b'<root><Properties></Properties><Properties></Properties></root>'):
            self.file.write_bytes(raw)
            with self.assertRaises(ValueError):self.limit.apply(60)
            self.assertEqual(self.file.read_bytes(),raw)
        self.file.unlink()
        with self.assertRaisesRegex(ValueError,'Abra o Roblox'):self.limit.apply(60)
        self.assertFalse(self.file.exists())

    def test_protected(self):
        self.file.chmod(stat.S_IREAD)
        try:
            with self.assertRaisesRegex(ValueError,'somente leitura'):self.limit.apply(40)
            self.assertEqual(self.file.read_bytes(),RAW)
        finally:self.file.chmod(stat.S_IWRITE|stat.S_IREAD)

    def test_versions(self):
        studio=self.folder/'GlobalBasicSettings_99_Studio.xml'
        studio.write_bytes(b'Studio')
        self.limit.apply(20)
        other=self.folder/'GlobalBasicSettings_100.xml'
        other.write_bytes(RAW.replace(b'>999<',b'>120<'))
        self.limit.before_open()
        self.assertEqual(self.limit.status()['current'],'20')
        self.limit.restore()
        self.assertEqual(other.read_bytes(),RAW.replace(b'>999<',b'>120<'))
        self.assertEqual(self.file.read_bytes(),RAW)
        self.assertEqual(studio.read_bytes(),b'Studio')

    def test_concurrency(self):
        self.limit.apply('60')
        self.file.write_bytes(RAW)
        with ThreadPoolExecutor(8) as pool:list(pool.map(lambda _:self.limit.before_open(),range(30)))
        self.assertEqual(self.limit.status()['current'],'60')
        self.assertEqual(sum('reaplicado' in s for s in self.log),1)
        self.assertEqual(len(list(self.folder.glob('*.bak'))),1)

    def test_rollback(self):
        read=Path.read_bytes
        def check(path):
            result=read(path)
            if path==self.file and b'>20<' in result and not failures:
                failures.append('verification failed')
                return b'bad read'
            return result
        failures=[]
        with patch.object(Path,'read_bytes',check):
            with self.assertRaises(ValueError):self.limit.apply(20)
        self.assertEqual(self.file.read_bytes(),RAW)
        self.assertFalse(self.make().data['enabled'])

    def test_removed_version(self):
        self.limit.apply(20)
        self.file.unlink()
        other=self.folder/'GlobalBasicSettings_14.xml'
        other.write_bytes(RAW)
        self.limit.before_open()
        self.limit.restore()
        self.assertEqual(other.read_bytes(),RAW)
        self.assertFalse(self.file.exists())

    def test_empty_sibling(self):
        raw=RAW.replace(b'<roblox>',b'<roblox><Item><Properties/></Item>')
        self.assertEqual(fps.document(raw)[1](60),raw.replace(b'>999<',b'>60<'))

    def test_lock_and_fallback(self):
        self.limit.apply('20')
        self.file.write_bytes(RAW)
        with patch.object(fps,'replace_checked',side_effect=PermissionError()) as blocked:
            self.limit.before_open()
            self.assertEqual(blocked.call_count,2)
            self.assertIn('Falha',self.log[-1])
        self.limit.before_open()
        self.limit.save(originals={})
        self.make().restore()
        self.assertEqual(self.file.read_bytes(),RAW)

if __name__=='__main__':unittest.main()
