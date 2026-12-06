"""Deploy only live scores and racing reviews with the verified site publisher."""
import fcntl
import importlib.util
from pathlib import Path


FILES = """football/live_score_feed.py
football/daily_scores.py
football/football_forecasts.py
football/macau_odds.py
football/local_evidence_review.py
football/racing_commentary.py
football/racing_review_evidence.py
football/review_briefs.py
football/review_digest.py
public/daily-core.mjs
public/daily-page.mjs
public/evidence-review.css
public/evidence-review.mjs
public/horse-profile.mjs
public/racing-page.mjs
public/review-briefs.mjs
sync_live_score_feed.py
worker.py""".splitlines()


if __name__ == '__main__':
    spec = importlib.util.spec_from_file_location('site_release', Path(__file__).with_name('publish-official-odds-20261206.py'))
    release = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(release)
    release.FILES = FILES
    with open('/var/lock/fengyi-official-odds-release.lock','w') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX | fcntl.LOCK_NB)
        release.main()
