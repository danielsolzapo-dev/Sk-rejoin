"""Run every standalone test in a fresh process and disposable Windows profile."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]


def main():
    tests = sorted((ROOT / 'tests').glob('test_*.py'))
    if not tests:
        raise SystemExit('No tests found')
    failures = []
    for test in tests:
        start = time.monotonic()
        with tempfile.TemporaryDirectory(prefix='sk-test-') as folder:
            env = dict(os.environ, LOCALAPPDATA=folder, APPDATA=folder, TEMP=folder,
                       TMP=folder, PYTHONUTF8='1', PYTHONDONTWRITEBYTECODE='1')
            try:
                result = subprocess.run([sys.executable, str(test)], cwd=ROOT, env=env,
                                        stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                        encoding='utf8', errors='replace', timeout=240)
                for line in result.stdout.splitlines():
                    if not line.startswith('SK_VISUAL_PREVIEW='):
                        print(line)
                ok = result.returncode == 0
            except subprocess.TimeoutExpired:
                print('Timeout after 240 seconds')
                ok = False
            if not ok:
                failures.append(test.name)
            print('PASS' if ok else 'FAIL', test.name, f'{time.monotonic()-start:.2f}s', flush=True)
    print(f'{len(tests)-len(failures)}/{len(tests)} passed', *failures)
    return int(bool(failures))


if __name__ == '__main__':
    sys.exit(main())
