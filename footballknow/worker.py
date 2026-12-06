"""Refresh live data frequently and let durable backfills share bounded background work."""
import logging
import os
import shlex
import signal
import subprocess
import sys
import threading
import time
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from pydantic import BaseModel

from football.changelog import diff_live, merge_log
from football.files import PUBLIC, ROOT, publish, read_json
from football.leagues import league_path
from football.sync_control import read_control

LOG = logging.getLogger('football.sync')
STOP = threading.Event()
PAUSED = threading.Event()
DEFAULT_SECONDS = 60
MINIMUM_SECONDS = 30
BACKOFF_CEILING = 900
LEAGUES = ['epl', 'laliga', 'ucl', 'seriea', 'bundesliga']

# name, script, group shown on the status page
JOBS: list[tuple[str, str, str]] = [
    ('evidence-reviews', 'sync_evidence_reviews.py', 'lineups'),
    ('recommendations', 'sync_recommendations.py', 'lineups'),
    ('football-rounds', 'sync_football_rounds.py', 'scores'),
    ('football-forecasts', 'sync_football_forecasts.py', 'lineups'),
    ('macau-odds', 'sync_macau_odds.py', 'odds'),
    ('hkjc-football-odds', 'sync_hkjc_football_odds.py', 'odds'),
    ('live-score-feed', 'sync_live_score_feed.py', 'scores'),
    ('daily-football', 'sync_daily_football.py', 'scores'),
    ('daily-research', 'sync_match_research.py', 'lineups'),
    ('stock-forecasts', 'sync_stock_forecasts.py', 'finance'),
    ('racing-forecasts', 'sync_racing.py forecasts', 'racing'),
    ('finance-backfill', 'sync_backfill.py companies', 'finance'),
    ('racing-research', 'sync_backfill.py horse-research --limit 12', 'racing'),
    ('finance-cn', 'sync_equities.py cn', 'finance'),
    ('finance-us', 'sync_equities.py us', 'finance'),
    ('finance-volume', 'sync_equities.py volume', 'finance'),
    ('live', 'sync_live.py', 'scores'), ('catalogue', 'sync_data.py', 'catalogue'),
    ('history', 'sync_history.py', 'history'), ('names', 'sync_names.py', 'names'),
    ('laliga-live', 'sync_laliga.py live', 'scores'), ('laliga-catalogue', 'sync_laliga.py catalogue', 'catalogue'),
    ('laliga-history', 'sync_laliga.py history', 'history'), ('laliga-names', 'sync_laliga.py names', 'names'),
    ('ucl-live', 'sync_ucl.py live', 'scores'), ('ucl-catalogue', 'sync_ucl.py catalogue', 'catalogue'),
    ('ucl-history', 'sync_ucl.py history', 'history'), ('ucl-names', 'sync_ucl.py names', 'names'),
    *[(f'{league}-{kind}', f'sync_domestic.py {league} {kind}', group)
      for league in ['seriea', 'bundesliga']
      for kind, group in [('live', 'scores'), ('catalogue', 'catalogue'), ('history', 'history'), ('names', 'names')]],
    *[(f'{league}-{kind}', f'sync_rankings.py {league} {kind}', 'rankings')
      for league in LEAGUES for kind in ['standings', 'leaders']],
    *[(f'{league}-lineups', f'sync_match_details.py {league}', 'lineups') for league in LEAGUES],
    *[(f'{league}-odds', f'sync_odds.py {league}', 'odds') for league in LEAGUES],
    *[(f'{league}-news', f'sync_news.py {league}', 'news') for league in LEAGUES],
    *[(f'{league}-profiles', f'sync_profiles.py {league}', 'profiles') for league in LEAGUES],
    *[(f'finance-{kind}', f'sync_finance.py {kind}', 'finance') for kind in ['quotes', 'assets', 'companies', 'history', 'evaluation', 'catalogue']],
    *[(f'racing-{kind}', f'sync_racing.py {kind}', 'racing') for kind in ['meetings', 'catalogue', 'horses', 'directory', 'people', 'live']],
    ('odds-official-checks', 'sync_odds.py sources', 'odds'),
    ('portal-news', 'sync_portal_news.py', 'news'),
    *[(f'{league}-photos', f'sync_player_photos.py {league}', 'catalogue') for league in LEAGUES],
]


class JobStatus(BaseModel):
    intervalSeconds: int
    group: str = ''
    running: bool = False
    lastAttempt: str | None = None
    lastSuccess: str | None = None
    nextAttempt: str | None = None
    lastDurationMs: int | None = None
    runs: int = 0
    failures: int = 0
    consecutiveFailures: int = 0
    ok: bool | None = None
    message: str = '等待首次同步'


@dataclass
class Job:
    script: str
    status: JobStatus
    due: float = 0
    started: float = 0
    future: Future[str] | None = None


def sync_seconds(environ: dict[str, str] | None = None) -> int:
    """The shared cadence; FOOTBALL_SYNC_SECONDS may lengthen it, never below the floor."""
    raw = (environ if environ is not None else os.environ).get('FOOTBALL_SYNC_SECONDS', '')
    return max(MINIMUM_SECONDS, int(raw)) if raw.isdigit() else DEFAULT_SECONDS


def interval_overrides(environ: dict[str, str] | None = None) -> dict[str, int]:
    """Per-job exceptions, e.g. FOOTBALL_SYNC_OVERRIDES="names=3600,odds-official-checks=86400"."""
    raw = (environ if environ is not None else os.environ).get('FOOTBALL_SYNC_OVERRIDES', '')
    known = {name for name, _, _ in JOBS}
    result = {}
    for item in raw.split(','):
        name, _, seconds = item.strip().partition('=')
        if name in known and seconds.isdigit():
            result[name] = max(MINIMUM_SECONDS, int(seconds))
    return result


def job_table(environ: dict[str, str] | None = None) -> dict[str, Job]:
    base, overrides = sync_seconds(environ), interval_overrides(environ)
    defaults = {name: {'catalogue': 3600, 'history': 21600, 'names': 86400,
                      'rankings': 300, 'news': 900, 'odds': 300}.get(group, base)
                for name, _, group in JOBS}
    defaults.update({**{f'{league}-profiles': 86400 for league in LEAGUES},
                **{name: 900 for name in ['live', *[f'{league}-live' for league in LEAGUES if league != 'epl']]},
                'live-score-feed': 45, 'odds-official-checks': 86400, 'macau-odds': 120, 'hkjc-football-odds': 180,
                'finance-backfill': 300, 'racing-research': 300, 'evidence-reviews': 300,
                'stock-forecasts': 120, 'racing-forecasts': 300, 'football-rounds': 300, 'recommendations': 120,
                'daily-research': 300, 'finance-cn': 300, 'finance-us': 300, 'finance-volume': 300,
                'finance-companies': 86400, 'finance-catalogue': 86400, 'finance-history': 3600, 'finance-evaluation': 120,
                'racing-meetings': 300, 'racing-catalogue': 86400, 'racing-horses': 600,
                'racing-directory': 86400, 'racing-people': 1800, 'racing-live': 60,
                'portal-news': 300, **{f'{league}-photos': 3600 for league in LEAGUES}})
    return {name: Job(script, JobStatus(intervalSeconds=overrides.get(name, defaults.get(name, base)), group=group))
            for name, script, group in JOBS}


def max_workers(environ=None):
    raw = (environ if environ is not None else os.environ).get('FOOTBALL_SYNC_WORKERS', '2')
    return max(1, min(8, int(raw))) if raw.isdigit() else 2


class SyncPaused(Exception):
    pass


def retry_delay(interval: int, consecutive_failures: int) -> int:
    """Seconds from one start to the next: the interval, doubled per repeated failure."""
    if consecutive_failures <= 1:
        return interval
    return max(interval, min(BACKOFF_CEILING, interval * 2 ** (consecutive_failures - 1)))


LIVE_JOBS = {'live': 'epl', **{f'{league}-live': league for league in LEAGUES if league != 'epl'}}


def read_live(league: str) -> dict:
    try:
        return read_json(league_path(PUBLIC, league) / 'live.json')
    except (OSError, ValueError):
        return {}


def run_job(script: str, league: str | None = None) -> str:
    """Run one refresh; for score jobs, append what changed to the public change record."""
    before = read_live(league) if league else None
    message = run_script(script)
    if league:
        stamp = datetime.now(timezone.utc).isoformat()
        entries = diff_live(before, read_live(league), league, stamp)
        if entries:
            path = league_path(PUBLIC, league) / 'changes.json'
            try:
                previous = read_json(path) if path.exists() else {}
            except (OSError, ValueError):
                previous = {}
            publish(path, merge_log(previous, entries, stamp))
    return message


def run_script(script: str) -> str:
    if PAUSED.is_set() or STOP.is_set():
        raise SyncPaused()
    with subprocess.Popen([sys.executable, *shlex.split(script)], cwd=ROOT,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding='utf-8') as process:
        deadline = time.monotonic() + 600
        while True:
            cancelled = PAUSED.is_set() or STOP.is_set()
            expired = time.monotonic() >= deadline
            if cancelled or expired:
                process.terminate()
                try:
                    process.communicate(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.communicate()
                if cancelled:
                    raise SyncPaused()
                raise subprocess.TimeoutExpired(script, 600)
            try:
                stdout, _ = process.communicate(timeout=.5)
                break
            except subprocess.TimeoutExpired:
                continue
        if process.returncode:
            raise OSError('上游读取或解析失败；保留最近一次成功资料')
        return stdout.strip()[-300:] or '同步完成'


def settle(job: Job, name: str, clock: float, stamp: datetime) -> None:
    """Record a finished run and schedule the next start relative to this run's start."""
    status = job.status
    try:
        status.message = job.future.result()
        status.ok = True
        status.lastSuccess = stamp.isoformat()
        status.consecutiveFailures = 0
        LOG.info('%s refreshed', name)
    except SyncPaused:
        status.message = '管理员已暂停同步；保留最近成功资料'
    except (OSError, subprocess.TimeoutExpired):
        status.ok = False
        status.failures += 1
        status.consecutiveFailures += 1
        status.message = '同步失败，已保留上次资料；稍后自动重试'
        LOG.warning('%s refresh failed (%s in a row)', name, status.consecutiveFailures)
    status.running = False
    status.runs += 1
    status.lastDurationMs = round((clock - job.started) * 1000)
    job.future = None
    delay = retry_delay(status.intervalSeconds, status.consecutiveFailures)
    if name in {'football-forecasts', 'live-score-feed'}:
        delay = status.intervalSeconds
    job.due = max(clock, job.started + delay)
    status.nextAttempt = (stamp + timedelta(seconds=job.due - clock)).isoformat()


def snapshot(jobs: dict[str, Job], running: bool, started_at: str) -> dict:
    states = [job.status for job in jobs.values()]
    return {'running': running, 'paused': PAUSED.is_set(), 'maxConcurrentJobs': max_workers(),
            'heartbeat': datetime.now(timezone.utc).isoformat(), 'startedAt': started_at,
            'syncSeconds': sync_seconds(),
            'summary': {'total': len(states), 'ok': sum(s.ok is True for s in states),
                        'failed': sum(s.ok is False for s in states), 'pending': sum(s.ok is None for s in states)},
            'jobs': {name: job.status.model_dump() for name, job in jobs.items()}}


def stop_worker(signum: int, frame: object) -> None:
    STOP.set()


PRIORITY_JOBS = ('live-score-feed', 'macau-odds', 'hkjc-football-odds', 'daily-football', 'football-forecasts')


def restore_schedule(jobs, previous, clock, stamp):
    """Keep fresh background work off the startup queue; live checks still run immediately."""
    records = previous.get('jobs', {}) if isinstance(previous, dict) else {}
    if not isinstance(records, dict):
        return
    for name, job in jobs.items():
        if name in PRIORITY_JOBS or not isinstance(records.get(name), dict):
            continue
        try:
            saved = JobStatus.model_validate({**records[name], 'intervalSeconds': job.status.intervalSeconds,
                                               'group': job.status.group})
            attempted = datetime.fromisoformat(saved.lastAttempt.replace('Z', '+00:00'))
            if attempted.tzinfo is None or attempted > stamp:
                continue
        except (ValueError, TypeError, AttributeError):
            continue
        age = (stamp - attempted).total_seconds()
        delay = retry_delay(saved.intervalSeconds, saved.consecutiveFailures)
        remaining = 0 if saved.running else max(0, delay - age)
        saved.running = False
        job.status, job.started, job.due = saved, clock - age, clock + remaining
        saved.nextAttempt = (stamp + timedelta(seconds=remaining)).isoformat()


def dispatch_forecast(jobs, executor, clock, stamp):
    if PAUSED.is_set() or STOP.is_set() or any(jobs[name].future is not None for name in PRIORITY_JOBS):
        return False
    if max_workers() == 1 and any(other.future is not None for name, other in jobs.items() if name not in PRIORITY_JOBS):
        return False
    due = [name for name in PRIORITY_JOBS if clock >= jobs[name].due]
    if not due:
        return False
    # Rotate the dedicated lane so a failing score source cannot starve odds or forecasts.
    name = min(due, key=lambda n: (jobs[n].status.lastAttempt is not None, jobs[n].started))
    job = jobs[name]
    job.status.running = True
    job.status.lastAttempt = stamp.isoformat()
    job.started = clock
    job.future = executor.submit(run_job, job.script)
    return True


def main() -> None:
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')
    signal.signal(signal.SIGTERM, stop_worker)
    signal.signal(signal.SIGINT, stop_worker)
    jobs = job_table()
    try:
        previous = read_json(PUBLIC / 'sync-status.json')
    except (OSError, ValueError):
        previous = {}
    restore_schedule(jobs, previous, time.monotonic(), datetime.now(timezone.utc))
    started_at = datetime.now(timezone.utc).isoformat()
    published = 0.0
    general_workers = max(1, max_workers() - 1)
    with ThreadPoolExecutor(max_workers=general_workers) as executor, ThreadPoolExecutor(max_workers=1) as forecast_executor:
        while not STOP.is_set():
            clock, stamp, changed = time.monotonic(), datetime.now(timezone.utc), False
            paused = not read_control()['enabled']
            if paused != PAUSED.is_set():
                PAUSED.set() if paused else PAUSED.clear()
                changed = True
            for name, job in jobs.items():
                if job.future and job.future.done():
                    settle(job, name, clock, stamp)
                    changed = True
            changed = dispatch_forecast(jobs, forecast_executor, clock, stamp) or changed
            slots = general_workers - sum(job.future is not None for name, job in jobs.items() if name not in PRIORITY_JOBS)
            if max_workers() == 1 and any(jobs[name].future is not None for name in PRIORITY_JOBS):
                slots = 0
            fast = lambda name, job: job.status.group in {'scores', 'odds'} or name in {'football-forecasts', 'finance-quotes', 'finance-assets', 'racing-meetings', 'racing-live', 'portal-news'}
            background_running = sum(job.future is not None and not fast(name, job) for name, job in jobs.items())
            for name, job in sorted(jobs.items(), key=lambda item: (
                    not (item[0] == 'football-forecasts' and clock >= item[1].due),
                    item[1].due, item[1].status.group != 'scores')):
                if name in PRIORITY_JOBS:
                    continue
                available = fast(name, job) or background_running < max(1, max_workers() - 1)
                if not paused and slots > 0 and available and job.future is None and clock >= job.due:
                    job.status.running = True
                    job.status.lastAttempt = stamp.isoformat()
                    job.started = clock
                    job.future = executor.submit(run_job, job.script, LIVE_JOBS.get(name))
                    slots -= 1
                    background_running += int(not fast(name, job))
                    changed = True
            if changed or clock - published >= 5:
                publish(PUBLIC / 'sync-status.json', snapshot(jobs, True, started_at))
                published = clock
            STOP.wait(1)
    publish(PUBLIC / 'sync-status.json', snapshot(jobs, False, started_at))


if __name__ == '__main__':
    main()
