"""Deploy only the late-odds selection fix, with pinned hashes and rollback."""
import argparse, fcntl, hashlib, json, os, re, shutil, sqlite3, subprocess, tempfile, time
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import urlopen

ROOT = Path('/opt/footballknow')
NAME = 'football/recommendation_candidates.py'
sha = lambda raw: hashlib.sha256(raw).hexdigest()

def service(action):
    subprocess.run(['systemctl', action, 'footballknow-web.service', 'footballknow-worker.service'], check=True, timeout=650)

def replace(target, raw, metadata):
    with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as handle:
        handle.write(raw); temp = Path(handle.name)
    temp.chmod(metadata.st_mode & 0o777); os.chown(temp, metadata.st_uid, metadata.st_gid)
    os.replace(temp, target)

def main():
    parser = argparse.ArgumentParser(); parser.add_argument('--revision', required=True); parser.add_argument('--manifest', required=True); parser.add_argument('--check-only', action='store_true'); args = parser.parse_args()
    assert re.fullmatch('[0-9a-f]{40}', args.revision)
    assert 'inwesting.shop' in Path('/etc/caddy/Caddyfile').read_text()
    items = json.loads(Path(args.manifest).read_text())['files']; assert len(items)==1 and items[0]['path']==NAME
    item = items[0]; target = ROOT/NAME
    assert not target.is_symlink() and target.resolve().is_relative_to(ROOT.resolve())
    old = target.read_bytes(); metadata = target.stat()
    with urlopen(f'https://raw.githubusercontent.com/hkmszcxyyykf4632/12/{args.revision}/footballknow/{NAME}', timeout=40) as response:
        raw = response.read(200000)
    assert len(raw)==item['bytes'] and sha(raw)==item['sha256']; compile(raw, NAME, 'exec')
    assert old==raw or item['previousSha256'] in {sha(old), sha(old.replace(b'\r\n',b'\n'))}, 'Live version differs'
    if args.check_only:
        print(json.dumps({'status':'verified','revision':args.revision,'file':NAME})); return
    if old==raw:
        print('FENGYI_RACING_SELECTION_ALREADY_CURRENT'); return
    backup = Path('/var/backups/footballknow')/('racing-selection-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ'))
    backup.mkdir(parents=True,mode=0o700); shutil.copy2(target,backup/target.name)
    for name in ['racing-analysis.sqlite3','recommendations.sqlite3']:
        path=Path('/var/lib/footballknow')/name
        if path.is_file():
            with closing(sqlite3.connect(path)) as source, closing(sqlite3.connect(backup/name)) as dest: source.backup(dest)
    (backup/'manifest.json').write_text(json.dumps(items))
    service('stop')
    try:
        assert target.read_bytes()==old
        replace(target,raw,metadata)
        subprocess.run([str(ROOT/'.venv/bin/python'),'-c','from football import recommendation_candidates,recommendations; import server; assert "selectionMarket" in recommendation_candidates.Candidate.model_fields'],cwd=ROOT,check=True,timeout=60,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','FOOTBALL_STATE_DIR':'/var/lib/footballknow'})
        service('start')
        for attempt in range(20):
            try:
                with urlopen('http://127.0.0.1:8765/api/recommendations',timeout=10) as response: assert response.status==200
                break
            except OSError:
                if attempt==19: raise
                time.sleep(1)
        assert sha(target.read_bytes())==item['sha256']
    except Exception:
        service('stop'); replace(target,old,metadata); service('start'); raise
    print(json.dumps({'status':'published','revision':args.revision,'file':NAME,'backup':str(backup),'forecastsRewritten':False}))
    print('FENGYI_RACING_SELECTION_PUBLISHED')

if __name__=='__main__':
    with open('/var/lock/fengyi-racing-selection.lock','w') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB); main()
