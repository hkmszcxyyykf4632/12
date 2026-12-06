"""Reuse the site's static-only publisher for mobile and legacy shoe compatibility."""
import fcntl
import importlib.util
from pathlib import Path

FILES = ["baccarat-core.mjs","baccarat-page.mjs","baccarat/baccarat-offline.html","baccarat/game.js","baccarat/sw.js"]

if __name__ == '__main__':
    spec = importlib.util.spec_from_file_location('static_release', Path(__file__).with_name('publish-baccarat-cumulative-20261201.py'))
    release = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(release)
    release.FILES = FILES
    with open('/var/lock/fengyi-official-odds-release.lock', 'w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        release.main()
