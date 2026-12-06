"""Narrow, hash-verified release; keeps state and sealed predictions in place."""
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
FILES = ['football/daily_scores.py', 'football/evidence_reviews.py', 'football/football_forecasts.py',
         'football/odds.py', 'football/odds_forecast.py', 'football/odds_reference.py',
         'football/odds_signals.py', 'football/recommendation_candidates.py', 'football/recommendations.py',
         'football/macau_odds.py', 'football/recommendation_explanation.py', 'football/review_digest.py',
         'public/competition-feed.mjs', 'public/daily-page.mjs', 'public/evidence-review.mjs',
         'public/recommendations.mjs', 'public/recommendation-explanation.mjs',
         'public/repository.mjs', 'public/settlement.mjs', 'server.py', 'worker.py', 'sync_macau_odds.py']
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


def read_api(path):
    for attempt in range(20):
        try:
            with urlopen('http://127.0.0.1:8765' + path, timeout=15) as response:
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
        old = target.read_bytes() if target.exists() else None
        with urlopen(PREFIX + args.revision + '/footballknow/' + item['path'], timeout=40) as response:
            raw = response.read(2_000_001)
        assert len(raw) == item['bytes'] and sha(raw) == item['sha256'], item['path']
        if old != raw:
            assert (old is None and item['previousSha256'] is None) or (old is not None and item['previousSha256'] in (sha(old), sha(old.replace(b'\r\n', b'\n')))), item['path']
        if target.suffix == '.py':
            compile(raw, str(target), 'exec')
        if old != raw:
            staged.append((target, raw, old, target.stat() if old is not None else (ROOT / 'server.py').stat()))
    if args.check_only:
        print(json.dumps({'status': 'verified', 'files': len(staged)}))
        return
    backup = Path('/var/backups/footballknow') / ('official-odds-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ'))
    backup.mkdir(parents=True, mode=0o700)
    service('stop', 'worker')
    applied = []
    try:
        for target, raw, old, stat in staged:
            if old is not None:
                dest = backup / target.relative_to(ROOT)
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(target, dest)
        for name in ['football-forecasts.sqlite3', 'recommendations.sqlite3']:
            source = STATE / name
            if source.is_file():
                with sqlite3.connect(source.as_uri() + '?mode=ro', uri=True) as src, sqlite3.connect(backup / name) as dest:
                    src.backup(dest)
        (backup / 'manifest.json').write_text(json.dumps(items))
        service('stop', 'web')
        for target, raw, old, stat in staged:
            assert (target.read_bytes() if target.exists() else None) == old
            replace(target, raw, stat)
            applied.append((target, old, stat))
        env = {**os.environ, 'FOOTBALL_STATE_DIR': str(STATE), 'PYTHONDONTWRITEBYTECODE': '1'}
        python = str(ROOT / '.venv/bin/python')
        subprocess.run([python, '-c', 'from football import macau_odds,review_digest,recommendation_explanation; import server,worker'], cwd=ROOT, env=env, check=True, timeout=60)
        service('start', 'web')
        read_api('/api/daily-football')
        read_api('/api/statistics/football')
        user = subprocess.check_output(['systemctl', 'show', 'footballknow-worker.service', '--property=User', '--value'], text=True).strip()
        command = (['runuser', '-u', user, '--'] if user else []) + [python, '-c', "from football.sync_control import read_control; from football.macau_odds import refresh; print(refresh() if read_control()['enabled'] else {'paused': True})"]
        collection = subprocess.run(command, cwd=ROOT, env=env, capture_output=True, text=True, timeout=180)
        print('OFFICIAL_SOURCE_CHECK', collection.returncode, collection.stdout[-1500:])
        for item in items:
            if item['path'].startswith('public/'):
                with urlopen('http://127.0.0.1:8765/' + item['path'][7:], timeout=15) as response:
                    assert sha(response.read()) == item['sha256']
        receipt = {'status': 'published', 'revision': args.revision, 'files': len(staged),
                   'backup': str(backup), 'officialCollectionExitCode': collection.returncode,
                   'publishedAt': datetime.now(timezone.utc).isoformat()}
        (backup / 'deployment-receipt.json').write_text(json.dumps(receipt))
        print(json.dumps(receipt))
        print('FENGYI_OFFICIAL_ODDS_PUBLISHED')
    except Exception:
        service('stop', 'web')
        for target, old, stat in reversed(applied):
            if old is None:
                target.unlink()
            else:
                replace(target, old, stat)
        service('start', 'web')
        raise
    finally:
        service('start', 'worker')


if __name__ == '__main__':
    with open('/var/lock/fengyi-official-odds-release.lock', 'w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        main()
