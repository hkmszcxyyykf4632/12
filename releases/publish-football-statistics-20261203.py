"""Apply the audited statistics fix; recover source results without changing forecasts."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess
import tempfile
import time
from datetime import datetime, timezone
from urllib.request import urlopen

ROOT = Path('/opt/footballknow')
STATE = Path('/var/lib/footballknow')
PREFIX = 'https://raw.githubusercontent.com/hkmszcxyyykf4632/12/'
FILES = ['football/daily_scores.py', 'football/football_rounds.py', 'football/football_statistics.py',
         'football/rankings.py', 'public/prediction-stats-page.mjs', 'public/statistics-scope.mjs']
sha = lambda raw: hashlib.sha256(raw).hexdigest()


def service(action, *units):
    subprocess.run(['systemctl', action, *['footballknow-' + unit + '.service' for unit in units]], check=True, timeout=650)


def replace(target, raw, stat):
    with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as output:
        output.write(raw)
        temp = Path(output.name)
    temp.chmod(stat.st_mode & 0o777)
    os.chown(temp, stat.st_uid, stat.st_gid)
    os.replace(temp, target)


def healthy():
    for attempt in range(20):
        try:
            with urlopen('http://127.0.0.1:8765/api/statistics/football', timeout=15) as response:
                assert response.status == 200
                return json.load(response)
        except OSError:
            if attempt == 19:
                raise
            time.sleep(1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--revision', required=True)
    parser.add_argument('--manifest', required=True)
    parser.add_argument('--check-only', action='store_true')
    args = parser.parse_args()
    assert re.fullmatch('[0-9a-f]{40}', args.revision)
    items = json.loads(Path(args.manifest).read_text())['files']
    assert {i['path'] for i in items} == set(FILES) and len(items) == len(FILES)
    staged = []
    for item in items:
        target = ROOT / item['path']
        assert target.resolve().is_relative_to(ROOT.resolve()) and not target.is_symlink()
        old = target.read_bytes()
        with urlopen(PREFIX + args.revision + '/footballknow/' + item['path'], timeout=40) as response:
            raw = response.read(2_000_001)
        assert len(raw) == item['bytes'] and sha(raw) == item['sha256'], item['path']
        assert item['previousSha256'] in (sha(old), sha(old.replace(b'\r\n', b'\n'))) or old == raw, item['path']
        if target.suffix == '.py':
            compile(raw, str(target), 'exec')
        if old != raw:
            staged.append((target, raw, old, target.stat()))
    if args.check_only:
        print(json.dumps({'status': 'verified', 'files': len(staged)}))
        return
    backup = Path('/var/backups/footballknow') / ('statistics-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ'))
    backup.mkdir(parents=True, mode=0o700)
    service('stop', 'worker')
    applied = []
    try:
        for target, raw, old, stat in staged:
            dest = backup / target.relative_to(ROOT)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(target, dest)
        for name in ['daily-football.json', 'football-rounds.json']:
            shutil.copy2(ROOT / 'public' / name, backup / name)
        with sqlite3.connect(STATE / 'football-forecasts.sqlite3') as src, sqlite3.connect(backup / 'football-forecasts.sqlite3') as dest:
            src.backup(dest)
        (backup / 'manifest.json').write_text(json.dumps(items))
        service('stop', 'web')
        for target, raw, old, stat in staged:
            assert target.read_bytes() == old
            replace(target, raw, stat)
            applied.append((target, old, stat))
        env = {**os.environ, 'FOOTBALL_STATE_DIR': str(STATE), 'PYTHONDONTWRITEBYTECODE': '1'}
        python = str(ROOT / '.venv/bin/python')
        subprocess.run([python, '-c', 'from football import football_rounds,football_statistics,daily_scores; import server'], cwd=ROOT, env=env, check=True, timeout=60)
        service('start', 'web')
        healthy()
        user = subprocess.check_output(['systemctl', 'show', 'footballknow-worker.service', '--property=User', '--value'], text=True).strip()
        command = (['runuser', '-u', user, '--'] if user else []) + [python, '-c', """
from football.football_rounds import refresh
from football.daily_scores import refresh_daily
from football.sync_control import read_control
if read_control()['enabled']:
    print('ROUND_RECOVERY', refresh(limit=6))
    try:
        result = refresh_daily()
        print('DAILY_RECOVERY', result.get('recoveredResults'))
    except OSError:
        print('PRIMARY_UNAVAILABLE_BACKUP_RESULTS_RETAINED')
"""]
        subprocess.run(command, cwd=ROOT, env=env, check=True, timeout=330)
        data = healthy()
        for item in items:
            if item['path'].startswith('public/'):
                with urlopen('http://127.0.0.1:8765/' + item['path'][7:], timeout=15) as response:
                    assert sha(response.read()) == item['sha256']
        print(json.dumps({'records': len(data['records']), 'settled': sum(r['status']=='settled' for r in data['records'])}))
    except Exception:
        service('stop', 'web')
        for target, old, stat in reversed(applied):
            replace(target, old, stat)
        service('start', 'web')
        raise
    finally:
        service('start', 'worker')
    print(json.dumps({'status': 'published', 'revision': args.revision, 'files': len(staged), 'backup': str(backup)}))
    print('FENGYI_STATISTICS_PUBLISHED')


if __name__ == '__main__':
    with open('/var/lock/fengyi-statistics-release.lock', 'w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        main()
