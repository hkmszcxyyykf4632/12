"""Publish only the reviewed Qishi Sutra catalogue, text and attribution files."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
from urllib.request import Request, urlopen

ROOT = Path('/srv/jingzang')
FILES = {'index.json', 'jingzang.js', 'books/qsj.json', 'qishi-sources.json'}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--revision', required=True)
    parser.add_argument('--manifest', required=True)
    parser.add_argument('--check-only', action='store_true')
    args = parser.parse_args()
    require(re.fullmatch('[0-9a-f]{40}', args.revision), 'Invalid commit')
    manifest = json.loads(Path(args.manifest).read_text(encoding='utf-8'))
    current = ROOT / 'current'
    require(current.is_symlink(), 'Expected culture release symlink')
    previous = current.resolve(strict=True)
    require(previous.is_relative_to((ROOT / 'releases').resolve()), 'Unexpected release root')
    meta = json.loads((previous / 'jingzang-release.json').read_text(encoding='utf-8'))
    require(meta['revision'] == manifest['previousRevision'], 'Culture release changed')
    require(len(manifest['files']) == len(FILES) and {x['path'] for x in manifest['files']} == FILES, 'Unexpected files')
    caddy = Path('/etc/caddy/Caddyfile').read_bytes()
    staged = {}
    for item in manifest['files']:
        name = item['path']
        target = previous / name
        require(not target.is_symlink() and target.parent.resolve().is_relative_to(previous), 'Unsafe target: ' + name)
        if item['previousSha256'] is None:
            require(not target.exists() and name not in meta['files'], 'New file already exists: ' + name)
        else:
            require(sha(target.read_bytes()) == item['previousSha256'] == meta['files'][name], 'Previous hash: ' + name)
        require(0 < item['bytes'] < 2000000, 'Unexpected file size')
        url = 'https://raw.githubusercontent.com/hkmszcxyyykf4632/12/' + args.revision + '/footballknow/public/jingzang/' + name
        with urlopen(url, timeout=40) as response:
            raw = response.read(item['bytes'] + 1)
        require(len(raw) == item['bytes'] and sha(raw) == item['sha256'], 'Downloaded hash: ' + name)
        staged[name] = raw
    old_index = json.loads((previous / 'index.json').read_text(encoding='utf-8'))
    new_index = json.loads(staged['index.json'])
    require([b for b in new_index if b['id'] != 'qsj'] == old_index, 'Existing books changed')
    added = [b for b in new_index if b['id'] == 'qsj']
    require(len(added) == 1 and added[0]['tradition'] == 'hanchuan' and len(added[0]['ch']) == 10, 'Book metadata')
    old_script = (previous / 'jingzang.js').read_text(encoding='utf-8')
    expected_script = old_script.replace('从汉译经典走近大乘佛教的思想与修行。', '从汉译经典走近佛教的思想与修行。')
    require(staged['jingzang.js'].decode('utf-8').replace('\r\n', '\n') == expected_script, 'Unexpected reader change')
    book = json.loads(staged['books/qsj.json'])
    source = json.loads(staged['qishi-sources.json'])
    require(len(book) == len(source['volumes']) == 10 and source['canonicalNumber'] == 'T0024', 'Ten volumes required')
    for i, chapter in enumerate(book):
        text = ''.join(chapter['p'])
        require(len(text) > 7000 and sha(text.encode('utf-8')) == source['volumes'][i]['textSha256'], 'Volume text: ' + str(i + 1))
    require('如是我聞。一時婆伽婆' in ''.join(book[0]['p']), 'Opening missing')
    require(book[-1]['p'][-1].endswith('佛說經已。諸比丘等。歡喜奉行。'), 'Conclusion missing')
    if args.check_only:
        print(json.dumps({'checked': True, 'previousRevision': meta['revision'], 'files': sorted(staged), 'volumes': 10}))
        return
    release = ROOT / 'releases' / args.revision
    link = ROOT / ('pending-' + args.revision)
    require(not release.exists() and not release.is_symlink() and not link.exists() and not link.is_symlink(), 'Release already exists')
    shutil.copytree(previous, release, symlinks=True)
    for name, raw in staged.items():
        target = release / name
        require(not target.is_symlink() and target.parent.resolve().is_relative_to(release), 'Unsafe release target')
        target.write_bytes(raw)
        meta['files'][name] = sha(raw)
    meta.pop('archiveSha256', None)
    meta.update(revision=args.revision, previousRevision=manifest['previousRevision'], publishedAt=datetime.now(timezone.utc).isoformat())
    (release / 'jingzang-release.json').write_text(json.dumps(meta, ensure_ascii=False), encoding='utf-8')
    require(current.resolve() == previous and Path('/etc/caddy/Caddyfile').read_bytes() == caddy, 'Server changed during staging')
    link.symlink_to(release)
    os.replace(link, current)
    try:
        for name, raw in staged.items():
            request = Request('https://tripitaka.shop/' + name + '?qishi=' + args.revision, headers={'Cache-Control': 'no-cache'})
            with urlopen(request, timeout=30) as response:
                received = response.read(len(raw) + 1)
            require(sha(received) == sha(raw), 'Public check: ' + name)
        require(Path('/etc/caddy/Caddyfile').read_bytes() == caddy, 'Caddy changed')
    except Exception:
        link.symlink_to(previous)
        os.replace(link, current)
        raise
    print(json.dumps({'revision': args.revision, 'previous': str(previous), 'updatedFiles': sorted(staged), 'volumes': 10, 'caddyUnchanged': True}))
    print('CULTURE_QISHI_UPDATED')


if __name__ == '__main__':
    main()
