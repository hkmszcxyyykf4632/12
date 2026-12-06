"""Publish the official Macau Slot and Dongqiudi live score readers."""
import fcntl
import importlib.util
from pathlib import Path


FILES = ["football/macau_scores.py","football/dongqiudi_scores.py","football/live_score_feed.py","public/daily-core.mjs","public/daily-page.mjs","public/score-reconciliation.mjs"]


if __name__ == '__main__':
    spec = importlib.util.spec_from_file_location('site_release', Path(__file__).with_name('publish-official-odds-20261206.py'))
    release = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(release)
    release.FILES = FILES
    with open('/var/lock/fengyi-official-odds-release.lock','w') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX | fcntl.LOCK_NB)
        release.main()
