"""Publish confirmed Dongqiudi team sheets and trigger the pre-kickoff forecast."""
import fcntl
import importlib.util
from pathlib import Path


FILES = ["football/dongqiudi_lineups.py", "football/football_forecasts.py", "football/match_research.py", "football/odds_forecast.py", "public/football-forecasts.mjs", "public/match-research.mjs"]


if __name__ == '__main__':
    spec = importlib.util.spec_from_file_location('site_release', Path(__file__).with_name('publish-official-odds-20261206.py'))
    release = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(release)
    release.FILES = FILES
    with open('/var/lock/fengyi-official-odds-release.lock','w') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX | fcntl.LOCK_NB)
        release.main()
