"""Independent live scores. Match by competition, kickoff and both clubs."""
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from .files import PUBLIC, USER_AGENT, publish, read_json
from .macau_odds import key_for

LEAGUES = {7: 'epl', 11: 'laliga', 17: 'seriea', 25: 'bundesliga', 572: 'ucl'}
BOARD = 'https://webws.365scores.com/web/games/allscores/'
FPL = 'https://fantasy.premierleague.com/api/fixtures/'
PATH = PUBLIC / 'live-score-updates.json'


def load(path):
    try:
        return read_json(path)
    except (OSError, ValueError):
        return {}


def instant(value):
    try:
        value = datetime.fromisoformat(str(value).replace('Z', '+00:00'))
        return value if value.tzinfo else None
    except (TypeError, ValueError):
        return None


def goals(value):
    return int(value) if type(value) in (int, float) and 0 <= value <= 99 and int(value) == value else None


def fetch(url):
    request = Request(url, headers={'User-Agent': USER_AGENT, 'Accept':'application/json'})
    with urlopen(request, timeout=9) as response:
        data = response.read(8_000_001)
        if len(data) > 8_000_000:
            raise ValueError('Oversize score response')
        age = int(response.headers.get('Age') or '0')
        if age > 150:
            raise ValueError('Score response has expired')
        observed = datetime.now(timezone.utc) - timedelta(seconds=max(0, age))
    return json.loads(data), observed.isoformat()


def scoreboard(at):
    params = {'appTypeId': 5, 'langId': 1, 'timezoneName': 'UTC', 'competitions': ','.join(map(str,LEAGUES)),
              'startDate': (at - timedelta(days=1)).strftime('%d/%m/%Y'), 'endDate': at.strftime('%d/%m/%Y')}
    source_url = BOARD + '?' + urlencode(params)
    data, observed = fetch(source_url)
    if not isinstance(data.get('games'), list):
        raise ValueError('Missing scoreboard')
    result = []
    for game in data['games']:
        league = LEAGUES.get(game.get('competitionId'))
        home, away = (game.get(s) or {} for s in ('homeCompetitor', 'awayCompetitor'))
        group, tag = game.get('statusGroup'), str(game.get('shortStatusText') or '').strip().lower()
        kickoff = instant(game.get('startTime'))
        h, a = goals(home.get('score')), goals(away.get('score'))
        if (not league or game.get('sportId') != 1 or game.get('isHomeAwayInverted') or not kickoff
                or kickoff > at or not home.get('name') or not away.get('name') or h is None or a is None):
            continue
        finished = tag == 'ft' or str(game.get('statusText','')).lower() in {'ended','full time','finished'}
        regular_clock = tag in {'1st half','2nd half','1h','2h','ht','halftime','half time','half-time','1st','2nd'} or game.get('statusText') in {'1st Half','2nd Half','Halftime'}
        if not (finished or group == 3 and regular_clock):
            continue
        if league=='ucl' and (game.get('gameTime') or 0)>100 and 'extra' in str(game.get('statusText','')).lower():
            continue
        if not str(game.get('id', '')).isdigit():
            continue
        clock = '' if finished else str(game.get('gameTimeDisplay') or '')[:12]
        label = '已完场' if finished else '中场休息' if tag in ('ht','halftime','half time') else '进行中'
        result.append({'league':league,'kickoff':kickoff.isoformat(),'home':home['name'],'away':away['name'],
                       'homeGoals':h,'awayGoals':a,'started':True,'finished':finished,'provisional':False,
                       'state':'finished' if finished else 'live','status':label,'clock':clock,'scoreScope':'90分钟含补时',
                       'scoreProvider':'365Scores','scoreSource':source_url,
                       'scoreUpdatedAt':observed,'roundNum':game.get('roundNum')})
    return result


def official_epl(at):
    catalogue, fixtures = load(PUBLIC/'data.json'), load(PUBLIC/'live.json')
    teams = {e.get('id'):e.get('name') for e in catalogue.get('teams',[]) if e.get('id') is not None}
    local = {m.get('fixtureId'):m for m in fixtures.get('matches',[]) if m.get('fixtureId') is not None}
    data, observed = fetch(FPL)
    if not isinstance(data, list):
        raise ValueError('Missing Premier League fixtures')
    result = []
    for item in data:
        match = local.get(item.get('id'))
        kick = instant(item.get('kickoff_time'))
        if (not match or not kick or not at-timedelta(days=2) < kick <= at or kick!=instant(match.get('kickoff'))
                or not item.get('started') or teams.get(item.get('team_h'))!=match['home']
                or teams.get(item.get('team_a'))!=match['away']):
            continue
        h,a = goals(item.get('team_h_score')),goals(item.get('team_a_score'))
        if h is None or a is None:
            continue
        final = item.get('finished') is True
        provisional = not final and item.get('finished_provisional') is True
        result.append({'league':'epl','kickoff':kick.isoformat(),'home':match['home'],'away':match['away'],
                       'homeGoals':h,'awayGoals':a,'started':True,'finished':final,'provisional':provisional,
                       'state':'finished' if final or provisional else 'live','status':'已完场' if final else '完场待确认' if provisional else '进行中',
                       'clock':'','scoreScope':'90分钟含补时','scoreProvider':'英超官方 FPL','scoreSource':FPL,
                       'scoreUpdatedAt':observed})
    return result


def gather(at=None):
    at = at or datetime.now(timezone.utc)
    earlier = load(PATH)
    retained = {key_for(r):r for r in earlier.get('rows',[]) if instant(r.get('kickoff')) and instant(r['kickoff'])>at-timedelta(days=35 if r.get('finished') else 3)}
    arrivals, failures = [], []
    with ThreadPoolExecutor(max_workers=2) as pool:
        pending = [(name,pool.submit(fn,at)) for name,fn in [('365Scores',scoreboard),('FPL',official_epl)]]
        for name,job in pending:
            try:
                arrivals.append(job.result())
            except (OSError, ValueError, KeyError, TypeError) as error:
                failures.append(name + ': ' + type(error).__name__)
    if not arrivals:
        raise OSError('Live-score providers unavailable: ' + ', '.join(failures))
    for batch in arrivals:
        # Each provider must identify a fixture uniquely before any scores can be used.
        block = {}
        for row in batch:
            key = key_for(row)
            if key:
                block[key] = None if key in block else row
        for key,row in block.items():
            if row is None:
                continue
            old = retained.get(key,{})
            if old.get('finished') and not row['finished']:
                continue
            if old.get('provisional') and not (row['finished'] or row['provisional']):
                continue
            # A dated official result is stronger than a second outlet's estimate.
            if (row['scoreProvider']=='英超官方 FPL' and not row['finished'] and not row['provisional']
                    and old.get('scoreProvider')=='365Scores' and old.get('homeGoals')==row['homeGoals']
                    and old.get('awayGoals')==row['awayGoals'] and old.get('clock')
                    and abs((instant(row['scoreUpdatedAt'])-instant(old['scoreUpdatedAt'])).total_seconds())<=120):
                row = {**row,'clock':old['clock'],'status':old['status'],'clockSource':old['scoreSource']}
            retained[key] = row
    value={'version':1,'checkedAt':at.isoformat(),'providersFailed':failures,'rows':list(retained.values())}
    publish(PATH,value)
    return value


def overlay(rows, snapshot):
    scores = {key_for(r):r for r in snapshot.get('rows',[]) if key_for(r)}
    if not scores:
        return rows
    seen = {}
    for r in rows:
        k=key_for(r)
        if k in scores:
            seen[k]=seen.get(k,0)+1
    result=[]
    for row in rows:
        key=key_for(row)
        score=scores.get(key)
        if not score or seen.get(key)!=1 or row.get('finished') and not score.get('finished'):
            result.append(row)
            continue
        when=instant(score.get('scoreUpdatedAt'))
        other=instant(row.get('scoreUpdatedAt') or row.get('updatedAt'))
        if not when or other and other>when and (row.get('started') or row.get('state') in {'postponed','cancelled','abandoned'}):
            result.append(row)
            continue
        patch={k:score[k] for k in ('started','finished','provisional','state','status','clock','scoreScope','scoreSource','scoreProvider','scoreUpdatedAt')}
        teams={s:{**row['teams'][s], 'goals':score[s+'Goals']} for s in ('home','away')}
        result.append({**row,**patch,'teams':teams})
    return result
