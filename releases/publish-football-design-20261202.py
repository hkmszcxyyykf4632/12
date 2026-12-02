"""Scoped static update; verify old and new content, back up, and roll back on failure."""
import argparse,fcntl,hashlib,json,os,re,shutil,tempfile
from datetime import datetime,timezone
from pathlib import Path
from urllib.request import urlopen
ROOT=Path('/opt/footballknow/public')
PREFIX='https://raw.githubusercontent.com/hkmszcxyyykf4632/12/'
FILES=['football-layout.mjs', 'match-form.mjs', 'football-design.css', 'football-forecasts.mjs', 'match-centre-research.mjs', 'matches-page.mjs', 'pages.mjs', 'player-page.mjs', 'rankings-page.mjs', 'team-page.mjs', 'ui.mjs', 'app.js', 'index.html']
sha=lambda b:hashlib.sha256(b).hexdigest()
def replace(target,raw,stat):
    with tempfile.NamedTemporaryFile(dir=target.parent,delete=False) as f:
        f.write(raw);temp=Path(f.name)
    owner=stat or ROOT.stat()
    temp.chmod(stat.st_mode&0o777 if stat else 0o644)
    os.chown(temp,owner.st_uid,owner.st_gid);os.replace(temp,target)
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--revision',required=True);parser.add_argument('--manifest',required=True);parser.add_argument('--check-only',action='store_true');args=parser.parse_args()
    assert re.fullmatch('[0-9a-f]{40}',args.revision)
    assert 'inwesting.shop' in Path('/etc/caddy/Caddyfile').read_text()
    manifest=json.loads(Path(args.manifest).read_text());items=manifest['files']
    assert [item['path'] for item in items]==FILES
    staged=[]
    for item in items:
        name=item['path'];target=ROOT/name
        assert target.resolve().is_relative_to(ROOT.resolve()) and not target.is_symlink()
        old=target.read_bytes() if target.exists() else None
        with urlopen(PREFIX+args.revision+'/footballknow/public/'+name,timeout=40) as r:raw=r.read(1000001)
        assert len(raw)==item['bytes'] and sha(raw)==item['sha256'],'New checksum: '+name
        if old==raw:continue
        previous=item['previousSha256']
        assert (old is None and previous is None) or (old is not None and previous in [sha(old),sha(old.replace(b'\r\n',b'\n'))]),'Live version differs: '+name
        staged.append((target,raw,old,target.stat() if target.exists() else None))
    print(json.dumps({'status':'verified','revision':args.revision,'files':len(staged)}),flush=True)
    if args.check_only:return
    backup=Path('/var/backups/footballknow')/('football-design-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ'))
    backup.mkdir(parents=True,mode=0o700)
    for target,raw,old,stat in staged:
        if old is not None:shutil.copy2(target,backup/target.name)
    (backup/'manifest.json').write_text(json.dumps(manifest))
    applied=[]
    try:
        for target,raw,old,stat in staged:
            assert (target.read_bytes() if target.exists() else None)==old
            replace(target,raw,stat);applied.append((target,old,stat))
        for item in items:
            with urlopen('http://127.0.0.1:8765/'+item['path'],timeout=15) as r:
                assert r.status==200 and sha(r.read())==item['sha256'],'HTTP checksum: '+item['path']
    except Exception:
        for target,old,stat in reversed(applied):
            if old is None:target.unlink(missing_ok=True)
            else:replace(target,old,stat)
        raise
    print(json.dumps({'status':'published','revision':args.revision,'files':len(staged),'backup':str(backup),'servicesRestarted':False}))
    print('FENGYI_FOOTBALL_DESIGN_PUBLISHED')
if __name__=='__main__':
    with open('/var/lock/fengyi-football-design.lock','w') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);main()
