"""Anonymous official Macau Slot pre-match markets, joined by league, teams and time."""
import json
import math
import re
import urllib.parse
import urllib.request
from collections import Counter
from datetime import datetime, timedelta, timezone

from .files import PUBLIC, publish, read_json
from .odds_reference import PREFERRED, HKJC_VIA

OFFICIAL = 'https://www.macau-slot.com/content/soccer/coming_bet.html'
BASE = 'https://www.macau-slot.com/event-api/cn/D/FB/'
DIRECTORY = 'coming/all/-/threeinone/-'
MARKETS = 'markets/coming/all/threeinone'
VIA = 'Macau Slot official'
HK = timezone(timedelta(hours=8))
TTL = timedelta(minutes=15)
LEAGUES = {'England Premier League': 'epl', 'Spain LALIGA': 'laliga',
           'Italy Serie A': 'seriea', 'Germany Bundesliga': 'bundesliga',
           'UEFA Champions League': 'ucl'}
IDS = {'700': 'epl', '740': 'laliga', '730': 'seriea', '720': 'bundesliga', '775': 'ucl'}
TEAM_ALIASES = {'Newcastle Utd': 'Newcastle United', 'Manchester Utd': 'Manchester United',
                'Paris St Germain': 'Paris Saint-Germain', 'Inter Milan': 'Internazionale',
                'Bayern Munich': 'Bayern Munich', 'Slavia Praha': 'Slavia Prague',
                'Bodo Glimt': 'Bodo/Glimt'}
FULL_TIME = '1649606456867012609'


def timestamp(value):
    try:
        stamp = datetime.fromisoformat(str(value).replace('Z', '+00:00'))
        return stamp if stamp.tzinfo else None
    except ValueError:
        return None


def source_time(value):
    try:
        return datetime.strptime(value, '%Y-%m-%d %H:%M:%S').replace(tzinfo=HK)
    except (ValueError, TypeError):
        return None


def request(path, payload, *, referer=OFFICIAL, timeout=20):
    data = urllib.parse.urlencode({'request_data': json.dumps(payload), 'token': ''}).encode()
    req = urllib.request.Request(BASE + path, data=data, headers={
        'User-Agent': 'Mozilla/5.0', 'Accept': 'application/json', 'Referer': referer,
        'Content-Type': 'application/x-www-form-urlencoded'})
    with urllib.request.urlopen(req, timeout=timeout) as response:
        raw = response.read(8 * 1024 * 1024 + 1)
    if len(raw) > 8 * 1024 * 1024:
        raise ValueError('Official market response exceeds size limit')
    return json.loads(raw)


def checked(response, at):
    clock = source_time(response.get('systime')) if isinstance(response, dict) else None
    if (not clock or response.get('errorCode') != 'success'
            or not -timedelta(minutes=2) <= at - clock <= timedelta(minutes=5)):
        raise ValueError('Official source response is invalid or stale')
    return response['data']


def handicap(value):
    try:
        parts = str(value).split('/')
        nums = [float(p) for p in parts]
        if len(nums) not in (1, 2) or any(not math.isfinite(n) or abs(n) > 10 or n * 2 != round(n * 2) for n in nums):
            return None
        if len(nums) == 2 and abs(nums[0] - nums[1]) != .5:
            return None
        return sum(nums) / len(nums)
    except (ValueError, TypeError):
        return None


def active(value):
    return value.get('status') == 'A' and value.get('displayed') == 'Y'


def parse_fixture(event, at):
    translation = event.get('translateName') or {}
    league = LEAGUES.get((translation.get('eventType') or {}).get('EN'))
    kickoff = source_time(event.get('start_time'))
    ident = str(event.get('ev_id', ''))
    if (not league or not re.fullmatch(r'\d{1,22}', ident) or not kickoff or kickoff <= at
            or not active(event) or event.get('settled') != 'N' or event.get('currentState') != '0'):
        return None
    teams = {side: (translation.get(side + 'Team') or {}).get('EN') for side in ('home', 'away')}
    if not all(isinstance(n, str) and n.strip() and '?' not in n for n in teams.values()) or teams['home'] == teams['away']:
        return None
    return {'sourceEventId': ident, 'league': league, 'kickoff': kickoff.astimezone(timezone.utc).isoformat(),
            'teams': teams, 'quotes': []}


def parse_markets(raw, fixture, at, source_clock):
    ident = fixture['sourceEventId']
    if str(raw.get('ev_id')) != ident or not active(raw):
        return []
    candidates = []
    for market in raw.get('markets', []):
        kind, keys = {'AH': ('asian-handicap', 'HA'), 'hl': ('total-goals', 'OU'),
                      'MR': ('90-minute-1x2', 'HDA')}.get(market.get('sort'), (None, ''))
        if (not kind or not active(market) or str(market.get('ev_id')) != ident
                or market.get('is_current') != '1' or market.get('hilo_type') != '0'
                or market.get('time_type_id') != FULL_TIME or market.get('settled') != 'N'):
            continue
        line = None if kind == '90-minute-1x2' else handicap(market.get('hcap_disp'))
        away = handicap(market.get('away_hcap_disp'))
        if kind == 'asian-handicap' and (line is None or away != -line):
            continue
        if kind == 'total-goals' and (line is None or line < 0 or away != line):
            continue
        outcomes = market.get('outcomes', [])
        prices = {}
        for outcome in outcomes:
            side = outcome.get('type')
            if (not active(outcome) or str(outcome.get('ev_id')) != ident
                    or side not in keys or outcome.get('fb_result') != side or side in prices):
                prices = {}
                break
            try:
                price = float(outcome['rate'])
                if not math.isfinite(price) or not 1 < price <= 10000:
                    raise ValueError('Invalid price')
                prices[side] = price
            except (ValueError, TypeError, KeyError):
                prices = {}
                break
        if set(prices) != set(keys):
            continue
        candidates.append({'provider': PREFERRED, 'via': VIA, 'source': OFFICIAL, 'officialUrl': OFFICIAL,
                           'sourceEventId': ident, 'sourceMarketId': str(market.get('ev_mkt_id', '')),
                           'fetchedAt': at.isoformat(), 'sourceClock': source_clock, 'quotedAt': None,
                           'scope': '90-minute', 'phase': 'latest', 'inPlay': False, 'kind': 'bookmaker',
                           'market': kind, 'line': line, 'prices': prices})
    counts = Counter(q['market'] for q in candidates)
    # Multiple main lines are ambiguous, never choose one by ordering.
    return [q for q in candidates if counts[q['market']] == 1]


def collect(fetcher=request, at=None):
    at = at or datetime.now(timezone.utc)
    directory = checked(fetcher(DIRECTORY, {}), at)
    if not isinstance(directory, dict) or not isinstance(directory.get('events'), list):
        raise ValueError('Official fixture directory has an unexpected schema')
    fixtures = [f for raw in directory['events'] if (f := parse_fixture(raw, at))]
    if len({f['sourceEventId'] for f in fixtures}) != len(fixtures):
        raise ValueError('Duplicate official fixture identities')
    for offset in range(0, len(fixtures), 25):
        batch = fixtures[offset:offset + 25]
        response = fetcher(MARKETS, {'events': ','.join(f['sourceEventId'] for f in batch)})
        rows = checked(response, at)
        if not isinstance(rows, list) or len({str(r.get('ev_id')) for r in rows}) != len(rows):
            raise ValueError('Official market identities are invalid')
        by_id = {str(r.get('ev_id')): r for r in rows}
        if not set(by_id) <= {f['sourceEventId'] for f in batch}:
            raise ValueError('Unexpected official market event')
        for fixture in batch:
            fixture['quotes'] = parse_markets(by_id.get(fixture['sourceEventId'], {}), fixture, at, response['systime'])
    return {'version': 1, 'provider': PREFERRED, 'source': OFFICIAL, 'updatedAt': at.isoformat(),
            'intervalSeconds': 120, 'events': fixtures,
            'meaning': '澳门官网全场主盘口；首次采集不等于开盘，不混入备用盘口、半场或即场盘。'}


def read_snapshot(name='macau-odds.json'):
    try:
        return read_json(PUBLIC / name)
    except (OSError, ValueError):
        return {}


def name_key(name, league):
    from .match_details import canonical
    return canonical(TEAM_ALIASES.get(name, name), league)


def key_for(row):
    league = row.get('league') or IDS.get(str(row.get('competitionId')))
    kickoff = timestamp(row.get('kickoff'))
    if not league or not kickoff:
        return None
    names = []
    for side in ('home', 'away'):
        team = (row.get('teams') or {}).get(side) or row.get(side)
        name = (team.get('originalName') or team.get('name')) if isinstance(team, dict) else team
        if not isinstance(name, str) or not name:
            return None
        names.append(name_key(name, league))
    return league, kickoff, *names


def overlay_rows(rows, snapshot=None, at=None, *, fallback_snapshot=None):
    """Attach current snapshots independently. Only a unique fixture within a provider can match."""
    at = at or datetime.now(timezone.utc)
    if snapshot is None:
        snapshot = read_snapshot()
        if fallback_snapshot is None:
            fallback_snapshot = read_snapshot('hkjc-football-odds.json')
    indexes = []
    for via, source in ((VIA, snapshot), (HKJC_VIA, fallback_snapshot or {})):
        stamp = timestamp(source.get('updatedAt'))
        if not stamp or not timedelta(0) <= at - stamp <= TTL:
            continue
        index = {}
        for fixture in source.get('events', []):
            key = key_for(fixture)
            if key:
                index.setdefault(key, []).append(fixture)
        indexes.append((via, stamp, index))
    result = []
    for original in rows:
        row = dict(original)
        row.pop('marketFixtureVerifiedAt', None)
        key = key_for(row)
        if key and not row.get('started') and not row.get('finished') and at < key[1]:
            quotes = [q for q in row.get('quotes', []) if not (q.get('via') in (VIA, HKJC_VIA) and q.get('phase') == 'latest')]
            verified = []
            for via, stamp, index in indexes:
                matches = index.get(key, [])
                if len(matches) != 1:
                    continue
                current = [q for q in matches[0]['quotes'] if q.get('via') == via and timestamp(q.get('fetchedAt')) == stamp]
                if current:
                    verified.append(stamp)
                    quotes.extend(current)
            row['quotes'] = quotes
            if verified:
                row['marketFixtureVerifiedAt'] = max(verified).isoformat()
        result.append(row)
    return result


def refresh(fetcher=request, at=None):
    at = at or datetime.now(timezone.utc)
    status_path = PUBLIC / 'macau-odds-status.json'
    try:
        snapshot = collect(fetcher, at)
        publish(PUBLIC / 'macau-odds.json', snapshot)
        try:
            daily = read_json(PUBLIC / 'daily-football.json').get('matches', [])
        except (OSError, ValueError):
            daily = []
        joined = overlay_rows(daily, snapshot, at, fallback_snapshot=read_snapshot('hkjc-football-odds.json'))
        from .odds_signals import observe
        observe(joined, at)
        mapped = [r['id'] for r in joined if any(q.get('via') == VIA and q.get('fetchedAt') == at.isoformat() for q in r.get('quotes', []))]
        status = {'ok': True, 'checkedAt': at.isoformat(), 'updatedAt': snapshot['updatedAt'],
                  'events': len(snapshot['events']), 'quotedEvents': sum(bool(f['quotes']) for f in snapshot['events']),
                  'mappedDailyEvents': len(mapped), 'mappedIds': mapped, 'source': OFFICIAL}
        publish(status_path, status)
        return status
    except (OSError, ValueError, KeyError, TypeError):
        publish(status_path, {'ok': False, 'checkedAt': at.isoformat(),
                             'updatedAt': read_snapshot().get('updatedAt'), 'source': OFFICIAL,
                             'message': '澳门官方盘口本次刷新未完成，保留原采集时间；过期报价不用于新预测。'})
        raise


def daily_snapshot(at=None):
    from . import live_score_feed
    value = read_json(PUBLIC / 'daily-football.json')
    scores = live_score_feed.load(PUBLIC / 'live-score-updates.json')
    rows = live_score_feed.overlay(value.get('matches', []), scores)
    return {**value, 'scoreFeedCheckedAt': scores.get('checkedAt'),
            'scoreboardFixtures': scores.get('scoreboardFixtures', []),
            'matches': overlay_rows(rows, at=at)}


def league_snapshot(league, at=None):
    from .leagues import league_path
    folder = league_path(PUBLIC, league)
    catalogue = read_json(folder / 'data.json')
    try:
        value = read_json(folder / 'market-odds.json')
    except (OSError, ValueError):
        value = {}
    if value.get('season') != catalogue.get('season'):
        value = {}
    existing = value.get('matches', {})
    rows = [{**m, 'league': league, 'quotes': existing.get(m['id'], [])} for m in catalogue.get('matches', [])]
    return {**value, 'version': 1, 'league': league, 'season': catalogue.get('season'),
            'matches': {m['id']: m.get('quotes', []) for m in overlay_rows(rows, at=at)},
            'macauUpdatedAt': read_snapshot().get('updatedAt')}
