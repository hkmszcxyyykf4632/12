"""Dongqiudi public match board, joined to known fixtures by competition, kickoff and both Chinese team labels."""
import re
from datetime import datetime, time, timedelta, timezone
from urllib.parse import urlencode

from .macau_odds import HK, timestamp

BOARD = 'https://api.dongqiudi.com/data/tab/new/soccer'
PAGE = 'https://m.dongqiudi.com/zhibo/'
PERIODS = {'1H': '上半场', '2H': '下半场', 'HT': '中场休息', 'FT': '已完场'}


def index_rows(daily):
    index = {}
    for match in daily:
        teams = match.get('teams') or {}
        home, away = (teams.get(s) or {} for s in ('home', 'away'))
        league, kick = match.get('competition'), timestamp(match.get('kickoff'))
        if not league or not kick or not home.get('label') or not away.get('label'):
            continue
        key = (league, kick, home['label'], away['label'])
        index[key] = None if key in index else match
    return index


def parse_event(event, index, at, observed):
    ident = str(event.get('match_id', ''))
    if event.get('relate_type') != 'match' or not re.fullmatch(r'\d{1,14}', ident):
        return None
    try:
        kick = datetime.strptime(f"{event['date_utc']} {event['time_utc']}", '%Y-%m-%d %H:%M:%S').replace(tzinfo=timezone.utc)
        reported = datetime.fromtimestamp(int(event['timestamp']), timezone.utc)
    except (OverflowError, OSError, KeyError, TypeError, ValueError):
        return None
    match = index.get((event.get('competition_name'), kick, event.get('team_A_name'), event.get('team_B_name')))
    if not match or kick > at or reported > observed + timedelta(seconds=30):
        return None
    period = event.get('minute_period')
    status = event.get('status')
    final = status == 'Played' and period == 'FT'
    if not (final or status == 'Playing' and period in {'1H', '2H', 'HT'}):
        return None
    if any(event.get(key) not in ('', None) for key in ('ets_A','ets_B','ps_A','ps_B')):
        return None
    if not final and at - reported > timedelta(minutes=25 if period == 'HT' else 3):
        return None
    scores = [str(event.get(k)) for k in ('fs_A', 'fs_B')]
    if not all(re.fullmatch(r'\d{1,2}', s) for s in scores):
        return None
    clock = ''
    if not final and period != 'HT':
        minute, extra = str(event.get('minute') or ''), str(event.get('minute_extra') or '')
        if minute.isdigit() and int(minute) <= 90 and (not extra or extra.isdigit() and int(extra) <= 30):
            clock = minute + ('+' + extra if extra and int(extra) else '') + "'"
    teams = match['teams']
    return {'league': match.get('league'), 'competitionId': match.get('competitionId'), 'kickoff': kick.isoformat(),
            'home': teams['home'].get('originalName') or teams['home']['name'],
            'away': teams['away'].get('originalName') or teams['away']['name'],
            'homeGoals': int(scores[0]), 'awayGoals': int(scores[1]), 'started': True, 'finished': final,
            'provisional': False, 'state': 'finished' if final else 'live', 'status': PERIODS[period], 'clock': clock,
            'scoreScope': '90分钟含补时', 'scoreProvider': '懂球帝', 'scoreSource': PAGE + ident,
            'scoreUpdatedAt': observed.isoformat(), 'sourceEventTime': reported.isoformat()}


def collect(at, fetcher, daily):
    start_day = at.astimezone(HK).date() - timedelta(days=1)
    start = datetime.combine(start_day, time.min, HK).astimezone(timezone.utc)
    query = urlencode({'start': start.strftime('%Y-%m-%d%H:%M:%S'), 'version': 576, 'init': 1,
                       'wfrom': 2, 'from': 'msite_com'})
    data, observed = fetcher(BOARD + '?' + query)
    rows = data.get('list')
    if not isinstance(rows, list):
        raise ValueError('Missing Dongqiudi football fixtures')
    index = index_rows(daily)
    return [score for row in rows if isinstance(row, dict)
            and (score := parse_event(row, index, at, timestamp(observed)))]
