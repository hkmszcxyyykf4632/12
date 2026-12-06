"""Read the public scoreboard used by Macau Slot's football live page."""
from datetime import timedelta, timezone
import re

from .macau_odds import LEAGUES, checked, request, source_time
from .odds_reference import PREFERRED

PAGE = 'https://www.macau-slot.com/content/soccer/livescore.html'
STATES = {'1': '上半场', 'H': '中场休息', '2': '下半场', 'F': '已完场'}


def parse_event(event, at, observed):
    names = event.get('translateName') or {}
    league = LEAGUES.get((names.get('eventType') or {}).get('EN'))
    kickoff = source_time(event.get('start_time'))
    state = event.get('state')
    if (not league or not kickoff or not at - timedelta(days=2) < kickoff <= at
            or state not in STATES or event.get('stage') != 'N'
            or str(event.get('bdSportId')) != '1' or str(event.get('num_sessions')) != '2'
            or not re.fullmatch(r'\d{1,22}', str(event.get('ev_id', '')))):
        return None
    home, away = [(names.get(side + 'Team') or {}).get('EN') for side in ('home', 'away')]
    if not all(isinstance(n, str) and n.strip() and '?' not in n for n in (home, away)) or home == away:
        return None
    score = re.fullmatch(r'(\d{1,2})\|(\d{1,2})', str(event.get('result', '')))
    if not score:
        return None
    h, a = map(int, score.groups())
    for key, value in (('home_score', h), ('away_score', a)):
        marker = event.get(key)
        if marker not in ('', None) and str(marker) != str(value):
            return None
    minute = str(event.get('minutes', ''))
    clock = ''
    if state in ('1', '2') and re.fullmatch(r'\d{1,3}', minute) and 0 <= int(minute) <= 130:
        elapsed, end = int(minute), 45 if state == '1' else 90
        if state == '1' or elapsed >= 45:
            clock = f"{end}+{elapsed - end}'" if elapsed > end else f"{elapsed}'"
    final = state == 'F' and (event.get('result_conf') == 'Y' or event.get('settled') == 'Y')
    provisional = state == 'F' and not final
    return {'league': league, 'kickoff': kickoff.astimezone(timezone.utc).isoformat(),
            'home': home, 'away': away, 'homeGoals': h, 'awayGoals': a, 'started': True,
            'finished': final, 'provisional': provisional, 'state': 'finished' if state == 'F' else 'live',
            'status': '完场待确认' if provisional else STATES[state], 'clock': clock,
            'scoreScope': '90分钟含补时', 'scoreProvider': PREFERRED, 'scoreSource': PAGE,
            'scoreUpdatedAt': observed.astimezone(timezone.utc).isoformat()}


def collect(at, fetcher=None):
    raw = fetcher('realtime/all/-', {}) if fetcher else request('realtime/all/-', {}, referer=PAGE, timeout=9)
    data = checked(raw, at)
    observed = source_time(raw.get('systime'))
    if not -timedelta(seconds=20) <= at - observed <= timedelta(seconds=90):
        raise ValueError('Macau live scoreboard is stale')
    if not isinstance(data, dict) or not isinstance(data.get('events'), list):
        raise ValueError('Missing Macau live scoreboard')
    return [row for e in data['events'] if isinstance(e, dict) and (row := parse_event(e, at, observed))]
