"""Only disposable profiles, simulated Win32 messages and offline release fixtures."""
import hashlib,json,os,sys,tempfile
from pathlib import Path
from unittest.mock import Mock,patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))


def check(tmp):
    import data_home as home
    import update,ui_text
    from features import personal as p,automatic as auto,releases
    assert home.LOCAL==tmp
    root=home.resolve()
    root.mkdir()
    (root/'preferences').write_bytes(b'fixture')
    dest=tmp/'chosen'
    dest.mkdir()
    home.schedule(root,dest)
    moved=home.resolve()
    assert moved==dest/'RejoinDesk' and moved!=root
    assert home.inventory(root)==home.inventory(moved) and home.resolve()==moved
    broken=tmp/'broken'
    broken.mkdir()
    home.schedule(moved,broken)
    with patch('data_home.shutil.copy2',lambda a,b:b.write_bytes(b'bad')):
        assert home.resolve()==moved and not (broken/'RejoinDesk').exists()
    assert home.resolve()==moved and home.warning
    with patch.object(home,'BASE',tmp),patch.object(home,'MARKER',tmp/'SK-Rejoin.portable'):
        home.MARKER.touch()
        assert home.resolve()==root
    for invalid in [root,root/'inside',dest/'RejoinDesk']:
        try:home.validate(moved,invalid)
        except ValueError:pass
        else:raise AssertionError(invalid)
    p.validate(p.DEFAULT)
    for key in ['Ctrl+N','F16','Alt+F4','Q','Ctrl+Ctrl+E']:
        try:p.validate(dict(p.DEFAULT,find=key))
        except ValueError:pass
        else:raise AssertionError(key)
    api=Mock()
    api.RegisterHotKey.side_effect=[True,False,True,True]
    stop=Mock()
    stop.wait.side_effect=[False,True]
    calls=[]
    def peek(ptr,*args):
        if calls:return 0
        ptr._obj.wParam=1200
        calls.append(1)
        return 1
    api.PeekMessageW.side_effect=peek
    events=[]
    p.listen(p.DEFAULT,stop,lambda *v:events.append(v),api)
    assert events==[(None,'Ctrl+Alt+S'),('all',None)] and api.UnregisterHotKey.call_count==3
    cfg=dict(mode='Horário',start='21:00',end='05:00',day='white',night='violet')
    assert auto.target(cfg,'21:00',None)=='white' and auto.target(cfg,'05:00',None)=='violet'
    cfg['mode']='Windows'
    for color in auto.COLORS:
        assert auto.target(dict(cfg,day=color),'12:00','light')==color
    assert auto.target(cfg,'12:00','dark')=='violet'
    ui_text.configure('en')
    assert ui_text.display('Contas')=='Accounts' and ui_text.display('Sem tradução')=='Sem tradução'
    ui_text.configure('invalid')
    assert ui_text.display('Contas')=='Contas'
    with patch.object(update,'_read_limited',return_value=b'[{"tag_name":"v1","published_at":"2026-01-31","body":"# Hi"}]'):
        assert releases.notes(1)==[('v1','2026-01-31','# Hi')]
    exe=tmp/'demo.exe'
    backup=tmp/'demo.exe.rollback'
    backup.write_bytes(b'fixture')
    (tmp/'demo.exe.rollback.version').write_text('0.15.7')
    info=dict(version='0.15.7',size=7,sha256=hashlib.sha256(b'fixture').hexdigest())
    with patch.object(update,'manifest',return_value=(info,False)):
        update.stage_previous(exe,tmp/'verified')
        assert (tmp/'verified').read_bytes()==b'fixture'
        backup.write_bytes(b'corrupt')
        try:update.stage_previous(exe,tmp/'altered')
        except ValueError:pass
        else:raise AssertionError('Modified file accepted')
    print('PASS migration, corrupt copy rollback, portable marker, shortcuts, Win32 conflicts, palettes, language fallback, release notes and previous file integrity')


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp:
        # Windows runners can supply TEMP in 8.3 form. Test with the actual local path.
        folder=Path(tmp).resolve(strict=True)
        with patch.dict(os.environ,LOCALAPPDATA=str(folder)):check(folder)
