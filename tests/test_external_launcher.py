"""External multi-instance admission and verified bootstrapper downloads."""
import hashlib
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import time
from unittest.mock import patch

with tempfile.TemporaryDirectory() as temporary:
    os.environ['LOCALAPPDATA'] = temporary
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    import app
    import bootstrapper as tool

    app.accounts.accounts = lambda: [{'userId': 1, 'username': 'first'}, {'userId': 2, 'username': 'second'}]
    app.MULTI_HANDLE = None
    player=Path(temporary)/'Roblox'
    assert app.GLOBAL_FPS.folder==player
    player.mkdir()
    xml=player/'GlobalBasicSettings_13.xml'
    original=b'<Properties><int name="FramerateCap">999</int></Properties>'
    xml.write_bytes(original)
    app.GLOBAL_FPS.apply('20')
    running = {99}
    launches = []
    active = {}

    def launch(name, place, job="", before_open=None):
        xml.write_bytes(original)  # simulate the last player overwriting settings
        assert before_open()
        assert xml.read_bytes()==original.replace(b'999',b'20')
        assert job == "", "Initial launch must use normal matchmaking even with BLOCK ACC"
        pid = 100 + len(launches)
        identity = 1 if name == 'first' else 2
        active.update(pid=pid, identity=identity, place=place)
        launches.append(name)
        running.add(pid)

    def compact(*args):
        now = time.monotonic()
        app.LIVE[active['identity']] = {'received': now, 'since': now, 'place': active['place'], 'session': str(active['pid']), 'jobId': 'server-' + str(active['pid'])}
        return (320, 240)

    class InlineThread:
        def __init__(self, target, **kwargs):
            self.target = target
        def start(self):
            self.target()

    with patch.object(app.threading, 'Thread', InlineThread), patch.object(app.windows, 'running', lambda: running.copy()), \
            patch.object(app.accounts, 'launch', launch), patch.object(app, 'wait_new_pid', lambda before: active['pid']), \
            patch.object(app.windows, 'process_stamp', lambda pid: pid * 10), patch.object(app.windows, 'compact', compact), \
            patch.object(app.QUEUE_CANCEL, 'wait', lambda seconds: False), \
            patch.object(app, 'block_enabled', lambda: True), \
            patch.object(app, 'choose_server', side_effect=AssertionError('Do not force a public server before launch')):
        app.start_job({'ids': [1, 2], 'place': 10, 'limit': 9})
    assert launches == ['first', 'second']
    assert len(running) == 3 and app.MULTI_OBSERVED and not app.BUSY and app.WAITING == 0
    assert all(app.STATUS[identity] == 'Online' for identity in (1, 2))

    # A transient failure must not stop a simulated automatic reconnect.
    attempts=[]
    def unavailable(name,place,job='',before_open=None):
        assert before_open()
        attempts.append(name)
        raise ValueError('Simulated client unavailable')
    app.BINDINGS.pop(1,None)
    xml.write_bytes(original)
    with patch.object(app.threading,'Thread',InlineThread),patch.object(app.windows,'running',return_value=set()),patch.object(app.accounts,'launch',unavailable),patch('features.global_fps.replace_checked',side_effect=PermissionError()):
        app.start_job({'ids':[1],'place':10},remember_place=False)
    assert attempts==['first'] and not app.BUSY
    assert any('Falha ao reaplicar' in r['event'] for r in app.accounts.read(app.HISTORY,[]))
    app.GLOBAL_FPS.restore()

    with patch.object(app, 'block_enabled', lambda: True):
        assert app.server_confirmed(1, app.LIVE[1])
        assert not app.server_confirmed(1, {**app.LIVE[1], 'jobId': ''})
        assert not app.server_confirmed(1, {**app.LIVE[1], 'jobId': app.LIVE[2]['jobId']})
        previous = app.LIVE[2]['jobId']
        app.LIVE[2]['jobId'] = ''
        assert not app.server_confirmed(1, app.LIVE[1])
        app.LIVE[2]['jobId'] = previous

    raw = b'MZ-test-release'
    info = {'version': '2.1.5', 'size': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'url': 'https://github.com/vnnaworks/weblauncher/releases/download/2.1.5/weblauncher.exe'}
    with patch.object(tool, 'release', lambda: info), patch.object(tool, 'urlopen', lambda *a, **k: io.BytesIO(raw)):
        result = tool.download()
    assert result['installed'] and Path(result['path']).read_bytes() == raw
    original = Path(result['path']).read_bytes()
    with patch.object(tool, 'release', lambda: info), patch.object(tool, 'urlopen', lambda *a, **k: io.BytesIO(b'corrupted')):
        try:
            tool.download()
            raise AssertionError('Bad release accepted')
        except ValueError:
            pass
    assert Path(result['path']).read_bytes() == original
    assert not list(tool.TOOLS.glob('**/*.download'))
    asset = {'name': 'weblauncher.exe', 'browser_download_url': info['url'], 'size': len(raw), 'digest': 'sha256:' + info['sha256']}
    valid = {'tag_name': '2.1.5', 'assets': [asset]}
    with patch.object(tool, 'urlopen', lambda *a, **k: io.BytesIO(json.dumps(valid).encode())):
        assert tool.release()['sha256'] == info['sha256']
    for bad in [{**asset, 'browser_download_url': 'https://example.com/weblauncher.exe'}, {**asset, 'digest': None}, {**asset, 'size': True}]:
        with patch.object(tool, 'urlopen', lambda *a, **k: io.BytesIO(json.dumps({'tag_name': '2.1.5', 'assets': [bad]}).encode())):
            try:
                tool.release()
                raise AssertionError('Invalid metadata accepted')
            except ValueError:
                pass
    print('PASS: external multi opens both accounts without reserved mutex; new processes and heartbeat confirmed; bounded verified release download; corrupted download preserves existing executable')
