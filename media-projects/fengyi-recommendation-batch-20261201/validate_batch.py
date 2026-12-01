"""Check the two new compositions without opening the user's browser."""
from pathlib import Path
import json
import os
import subprocess

P = Path(__file__).resolve().parent
NODE = Path('D:/Codex-local-video-tools/fengyi-20261128/npm-cache/_npx/938d4c0e63b51281/node_modules/node/bin/node.exe')
CLI = 'C:/Users/acer/.agents/skills/hyperframes/scripts/plugin-cli.mjs'
VERSION = '0.10.1'
TEMP = Path('D:/Codex-local-video-tools/fengyi-20261201')
TEMP.mkdir(exist_ok=True)
ENV = dict(os.environ, npm_execpath='C:/Program Files/nodejs/node_modules/npm/bin/npm-cli.js',
           npm_config_cache='D:/Codex-local-video-tools/fengyi-20261128/npm-cache',
           TEMP=str(TEMP), TMP=str(TEMP), HYPERFRAMES_NO_TELEMETRY='1')
ENV['PATH'] = str(NODE.parent) + os.pathsep + ENV['PATH']


def cli(studio, args, destination, timeout=240):
    result = subprocess.run([str(NODE), CLI, '--cli-version', VERSION, *args],
                            cwd=studio, env=ENV, capture_output=True, text=True,
                            encoding='utf-8', timeout=timeout)
    destination.write_text(result.stdout, encoding='utf-8')
    destination.with_suffix('.stderr.txt').write_text(result.stderr, encoding='utf-8')
    if result.returncode:
        raise RuntimeError(result.stderr[-1800:] + result.stdout[-1800:])
    return result.stdout


def main():
    for episode in json.loads((P / 'batch.json').read_text('utf-8'))['episodes']:
        folder = P / episode['folder']
        studio = folder / 'studio'
        assert (folder / 'asset-provenance.json').exists(), 'Composition not finished'
        report_file = folder / 'composition-check.json'
        cli(studio, ['check', '--json'], report_file)
        assert json.loads(report_file.read_text('utf-8'))['ok']
        cli(studio, ['snapshot', '--review', '--json', '--output', str(TEMP / 'review' / episode['event'])],
            folder / 'snapshot-review.json')
        print('CHECKED', episode['event'], flush=True)
    print('BATCH_CHECKS_COMPLETE', flush=True)


if __name__ == '__main__':
    main()
