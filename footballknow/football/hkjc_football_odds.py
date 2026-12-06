"""Read the standard anonymous full-time handicap market displayed by HKJC."""
import gzip
import io
import json
import math
import re
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

from .files import PUBLIC, USER_AGENT, publish, read_json
from .odds_reference import BACKUP, HKJC_PAGE, HKJC_VIA
from .macau_odds import handicap, timestamp

ENDPOINT = 'https://info.cld.hkjc.com/graphql/base-get/'
QUERY = Path(__file__).with_name('hkjc_queries') / 'football-handicap.graphql'
LEAGUES = {'EPL': 'epl', 'SFL': 'laliga', 'ISA': 'seriea', 'GSL': 'bundesliga'}
NAMES = {'AC Torino': 'Torino', 'CF Elche': 'Elche', 'Newcastle': 'Newcastle United',
         'Tottenham': 'Tottenham Hotspur', 'Bilbao': 'Athletic Club', 'Dortmund': 'Borussia Dortmund',
         'Elversberg': 'SV Elversberg', 'Stuttgart': 'VfB Stuttgart'}
MAX_BYTES = 8 * 1024 * 1024


def fetch(at):
    # The public page uses the compact, published matchList query, including its full field set.
    tokens = re.findall(r'[A-Za-z0-9_]+|[!$():{}\[\]]', QUERY.read_text(encoding='utf-8'))
    query = ''.join((' ' if i and token[0].isalnum() and tokens[i-1][-1].isalnum() else '') + token
                    for i, token in enumerate(tokens))
    variables = {'fbOddsTypes': ['HDC', 'EDC'], 'fbOddsTypesM': ['HDC', 'EDC'],
                 'featuredMatchesOnly': False, 'startDate': None, 'endDate': None, 'tournIds': None,
                 'matchIds': None, 'tournId': None, 'tournProfileId': None, 'subType': None,
                 'startIndex': None, 'endIndex': None, 'frontEndIds': None, 'earlySettlementOnly': False,
                 'showAllMatch': False, 'tday': None, 'tIdList': None}
    params = urllib.parse.urlencode({'query': query, 'variables': json.dumps(variables, separators=(',', ':'))})
    req = urllib.request.Request(ENDPOINT + '?' + params, headers={'Content-Type': 'application/json',
                                 'Accept': 'application/json', 'User-Agent': USER_AGENT})
    with urllib.request.urlopen(req, timeout=20) as response:
        date = parsedate_to_datetime(response.headers['Date'])
        age = int(response.headers.get('Age', '0'))
        if not date.tzinfo or not -120 <= (at-date).total_seconds() <= 300 or not 0 <= age <= 300:
            raise ValueError('HKJC response is stale')
        raw = response.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError('HKJC response exceeds size limit')
    if raw.startswith(bytes((31, 139))):
        with gzip.GzipFile(fileobj=io.BytesIO(raw)) as stream:
            raw = stream.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise ValueError('HKJC decoded response exceeds size limit')
    return json.loads(raw)


def parse(row, at):
    tournament = row.get('tournament') or {}
    league = LEAGUES.get(tournament.get('code'))
    if tournament.get('name_en') == 'UEFA Champions League':
        league = 'ucl'
    kickoff = timestamp(row.get('kickOffTime'))
    ident = str(row.get('id') or '')
    teams = {side: (row.get(side+'Team') or {}).get('name_en') for side in ('home', 'away')}
    if (not league or row.get('status') != 'PREEVENT' or not kickoff or kickoff <= at
            or not ident.isdecimal() or not all(isinstance(n, str) and n.strip() for n in teams.values())
            or teams['home'] == teams['away']):
        return None
    main = [(pool, line) for pool in row.get('foPools') or []
            if pool.get('oddsType') == 'HDC' and pool.get('inplay') is False and pool.get('status') == 'SELLINGSTARTED'
            for line in pool.get('lines') or [] if line.get('main') is True and line.get('status') == 'AVAILABLE']
    if len(main) != 1:
        return None
    pool, line = main[0]
    signed = handicap(line.get('condition'))
    prices = {}
    for leg in line.get('combinations') or []:
        side = leg.get('str')
        if (side not in ('H', 'A') or side in prices or leg.get('status') != 'AVAILABLE'
                or [s.get('str') for s in leg.get('selections') or []] != [side]):
            return None
        try:
            price = float(leg['currentOdds'])
        except (KeyError, TypeError, ValueError):
            return None
        if not math.isfinite(price) or not 1 < price <= 10000:
            return None
        prices[side] = price
    if signed is None or set(prices) != {'H', 'A'} or not pool.get('id') or not line.get('lineId'):
        return None
    quote = {'provider': BACKUP, 'via': HKJC_VIA, 'source': HKJC_PAGE, 'officialUrl': HKJC_PAGE,
             'sourceEventId': ident, 'sourceMarketId': str(pool['id']) + '/' + str(line['lineId']),
             'scope': '90-minute', 'market': 'asian-handicap', 'phase': 'latest', 'kind': 'bookmaker',
             'inPlay': False, 'line': signed, 'prices': prices, 'fetchedAt': at.isoformat(),
             'poolUpdatedAt': pool.get('updateAt'), 'quotedAt': None}
    return {'sourceEventId': ident, 'league': league, 'kickoff': kickoff.astimezone(timezone.utc).isoformat(),
            'teams': {k: NAMES.get(v,v) for k,v in teams.items()}, 'quotes': [quote]}


def collect(fetcher=fetch, at=None):
    at = at or datetime.now(timezone.utc)
    response = fetcher(at)
    rows = (response.get('data') or {}).get('matches')
    if response.get('errors') or not isinstance(rows, list):
        raise ValueError('HKJC football directory is incomplete')
    events = [event for row in rows if (event := parse(row, at))]
    if len({e['sourceEventId'] for e in events}) != len(events):
        raise ValueError('Duplicate HKJC fixture')
    return {'version': 1, 'provider': BACKUP, 'source': HKJC_PAGE, 'updatedAt': at.isoformat(), 'events': events}


def refresh(fetcher=fetch, at=None):
    from .macau_odds import overlay_rows
    from .odds_signals import observe
    at = at or datetime.now(timezone.utc)
    data_path, status_path = PUBLIC / 'hkjc-football-odds.json', PUBLIC / 'hkjc-football-odds-status.json'
    try:
        data = collect(fetcher, at)
        publish(data_path, data)
        try:
            daily = read_json(PUBLIC / 'daily-football.json')['matches']
        except FileNotFoundError:
            daily = []
        joined = overlay_rows(daily, fallback_snapshot=data, at=at)
        observe(joined, at)
        count = sum(any(q.get('via') == HKJC_VIA and q.get('fetchedAt') == at.isoformat()
                        for q in r.get('quotes', [])) for r in joined)
        status = {'ok': True, 'source': HKJC_PAGE, 'checkedAt': at.isoformat(), 'updatedAt': at.isoformat(),
                  'quotedEvents': len(data['events']), 'mappedDailyEvents': count}
    except (OSError, ValueError, KeyError, TypeError):
        try:
            previous = read_json(data_path)['updatedAt']
        except (OSError, ValueError, KeyError):
            previous = None
        publish(status_path, {'ok': False, 'source': HKJC_PAGE, 'checkedAt': at.isoformat(), 'updatedAt': previous})
        raise
    publish(status_path, status)
    return status
