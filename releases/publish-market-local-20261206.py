"""Publish the site-owned market and team analyses."""
import fcntl
import importlib.util
from pathlib import Path


FILES = [
    "football/ai.py",
    "football/finance.py",
    "football/macau_odds.py",
    "football/macau_scores.py",
    "football/market_sources.py",
    "football/market_commentary.py",
    "football/news_translation.py",
    "football/odds_reference.py",
    "football/reviews.py",
    "football/stock_analysis.py",
    "football/stock_automation.py",
    "football/stock_following.py",
    "football/text_ai.py",
    "public/admin.mjs",
    "public/analysis-page.mjs",
    "public/dashboard.mjs",
    "public/finance-page.mjs",
    "public/index.html",
    "public/interactive-qa.mjs",
    "public/pages.mjs",
    "public/review-panel.mjs",
    "server.py"
]


if __name__ == '__main__':
    spec = importlib.util.spec_from_file_location('site_release', Path(__file__).with_name('publish-official-odds-20261206.py'))
    release = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(release)
    release.FILES = FILES
    with open('/var/lock/fengyi-official-odds-release.lock','w') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX | fcntl.LOCK_NB)
        release.main()
