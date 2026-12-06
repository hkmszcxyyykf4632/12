"""Dongqiudi public match board, joined to known fixtures by competition, kickoff and both Chinese team labels."""
import re
from datetime import datetime, time, timedelta, timezone
from urllib.parse import urlencode

from .macau_odds import HK, timestamp

BOARD = 'https://api.dongqiudi.com/data/tab/new/soccer'
PAGE = 'https://m.dongqiudi.com/zhibo/'
PERIODS = {'1H': '上半场', '2H': '下半场', 'HT': '中场休息', 'FT': '已完场'}


TEAM_LABELS = {'云达不莱梅': '云达不来梅'}
COMPETITION_LABELS = {('82', '足总杯'): '英格兰足总杯', ('97', '日职联'): '日本J1'}


def fixture_key(competition, kick, home, away):
    return competition, kick, TEAM_LABELS.get(home, home), TEAM_LABELS.get(away, away)


def event_time(event):
    try:
        return datetime.strptime(f"{event['date_utc']} {event['time_utc']}", '%Y-%m-%d %H:%M:%S').replace(tzinfo=timezone.utc)
    except (KeyError, ValueError, TypeError):
        return None


def index_rows(daily):
    index = {}
    for match in daily:
        teams = match.get('teams') or {}
        home, away = (teams.get(s) or {} for s in ('home', 'away'))
        league, kick = match.get('competition'), timestamp(match.get('kickoff'))
        if not league or not kick or not home.get('label') or not away.get('label'):
            continue
        key = fixture_key(league, kick, home['label'], away['label'])
        index[key] = None if key in index else match
    return index


def parse_event(event, index, at, observed):
    ident = str(event.get('match_id', ''))
    if event.get('relate_type') != 'match' or not re.fullmatch(r'\d{1,14}', ident):
        return None
    kick = event_time(event)
    if not kick or not observed:
        return None
    try:
        reported = datetime.fromtimestamp(int(event['timestamp']), timezone.utc)
    except (OverflowError, OSError, KeyError, TypeError, ValueError):
        return None
    comp = event.get('competition_name')
    comp = COMPETITION_LABELS.get((str(event.get('competition_id')), comp), comp)
    match = index.get(fixture_key(comp, kick, event.get('team_A_name'), event.get('team_B_name')))
    if not match or kick > at or reported < kick or reported > observed + timedelta(seconds=30):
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


def source_fixture(event, at, observed):
    """A separate, source-namespaced schedule entry. Never creates a prediction identity."""
    ids = [str(event.get(k, '')) for k in ('match_id', 'competition_id', 'team_A_id', 'team_B_id')]
    names = [event.get(k) for k in ('competition_name', 'team_A_name', 'team_B_name')]
    kick = event_time(event)
    if (event.get('relate_type') != 'match' or str(event.get('suretime')) != '1' or not kick or not observed
            or not at - timedelta(days=3) < kick < at + timedelta(days=6)
            or not all(re.fullmatch(r'[1-9]\d{0,13}', v) for v in ids) or ids[2] == ids[3]
            or not all(isinstance(v, str) and 0 < len(v.strip()) <= 100 for v in names) or names[1] == names[2]):
        return None
    competition, home, away = (v.strip() for v in names)
    competition = COMPETITION_LABELS.get((ids[1], competition), competition)
    home, away = TEAM_LABELS.get(home, home), TEAM_LABELS.get(away, away)
    item = {'id': 'dqd:' + ids[0], 'competitionId': 'dqd:' + ids[1], 'competition': competition,
            'teams': {'home': {'id': 'dqd:' + ids[2], 'name': home, 'label': home, 'goals': None},
                      'away': {'id': 'dqd:' + ids[3], 'name': away, 'label': away, 'goals': None}},
            'kickoff': kick.isoformat(), 'day': kick.astimezone(HK).date().isoformat(),
            'source': PAGE + ids[0], 'scoreProvider': '懂球帝', 'scoreUpdatedAt': observed.isoformat()}
    if event.get('status') == 'Fixture' and not event.get('minute_period') and kick > at:
        return {**item, 'started': False, 'finished': False, 'state': 'scheduled', 'status': '未开赛', 'clock': ''}
    score = parse_event(event, {fixture_key(competition, kick, home, away): item}, at, observed)
    if not score:
        return None
    for side in ('home', 'away'):
        item['teams'][side]['goals'] = score[side + 'Goals']
    return {**item, **{k: score[k] for k in ('started','finished','provisional','state','status','clock','scoreScope','scoreSource','sourceEventTime')}}


def collect(at, fetcher, daily, *, include_board=False):
    start_day = at.astimezone(HK).date() - timedelta(days=1)
    start = datetime.combine(start_day, time.min, HK).astimezone(timezone.utc)
    query = urlencode({'start': start.strftime('%Y-%m-%d%H:%M:%S'), 'version': 576, 'init': 1,
                       'wfrom': 2, 'from': 'msite_com'})
    data, observed = fetcher(BOARD + '?' + query)
    rows = data.get('list')
    if not isinstance(rows, list):
        raise ValueError('Missing Dongqiudi football fixtures')
    index = index_rows(daily)
    observed = timestamp(observed)
    events = [row for row in rows if isinstance(row, dict)]
    scores = [score for row in events if (score := parse_event(row, index, at, observed))]
    if not include_board:
        return scores
    unique, identities = {}, {}
    for event in events:
        item = source_fixture(event, at, observed)
        if item:
            key = item['id']
            key2 = (item['competitionId'],item['kickoff'],item['teams']['home']['id'],item['teams']['away']['id'])
            identities[key2] = identities.get(key2, 0) + 1
            unique[key] = None if key in unique else (key2, item)
    return scores, [record[1] for record in unique.values() if record and identities[record[0]] == 1]
