"""Publish the named mobile and odds files with the pinned, verified release helper."""
import fcntl
import importlib.util
from pathlib import Path

FILES = """football/football_forecasts.py
football/macau_odds.py
football/odds_forecast.py
football/odds_reference.py
football/hkjc_football_odds.py
football/hkjc_queries/football-handicap.graphql
football/recommendation_candidates.py
football/recommendation_explanation.py
football/recommendations.py
football/score_reconciliation.py
sync_hkjc_football_odds.py
worker.py
public/daily-core.mjs
public/daily-page.mjs
public/football-forecasts.mjs
public/recommendation-explanation.mjs
public/score-reconciliation.mjs
public/settlement.mjs
public/app.js
public/ui.mjs
public/page-shell.mjs
public/baccarat-cumulative-ui.mjs
public/baccarat-page.mjs
public/baccarat-replay-ui.mjs
public/baccarat/index.html
public/baccarat/game.js
public/baccarat/baccarat-offline.html
public/baccarat/sw.js
public/baccarat/manifest.webmanifest
public/baccarat/icon-180.png
public/baccarat/icon-192.png
public/baccarat/icon-512.png""".splitlines()


def publish():
    location = Path(__file__).with_name('publish-official-odds-20261206.py')
    spec = importlib.util.spec_from_file_location('fengyi_release', location)
    release = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(release)
    release.FILES = FILES
    original = release.replace

    def install(target, raw, stat):
        allowed_directories = {release.ROOT / 'public/baccarat', release.ROOT / 'football/hkjc_queries'}
        if target.parent in allowed_directories:
            created = not target.parent.exists()
            target.parent.mkdir(exist_ok=True, mode=0o755)
            if created or target.parent == release.ROOT / 'public/baccarat':
                target.parent.chmod(0o755)
        original(target, raw, stat)

    original_open = release.urlopen

    def open_artifact(url, *args, **kwargs):
        try:
            return original_open(url, *args, **kwargs)
        except OSError as error:
            raise OSError(f'{url}: {error}') from error

    release.urlopen = open_artifact
    release.replace = install
    with open('/var/lock/fengyi-official-odds-release.lock', 'w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        release.main()


if __name__ == '__main__':
    publish()
