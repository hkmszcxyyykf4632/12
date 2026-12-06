"""Independent live scores. Match by competition, kickoff and both clubs."""
import json
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from .files import PUBLIC, USER_AGENT, publish, read_json
from .macau_odds import key_for
from . import dongqiudi_scores, macau_scores
from .odds_reference import PREFERRED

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


def choose_score(old, new):
    if not old:
        return new
    def phase(row):
        return 2 if row.get('finished') else 1 if row.get('provisional') else 0
    if phase(old) != phase(new):
        return new if phase(new) > phase(old) else old
    old_time, new_time = instant(old.get('scoreUpdatedAt')), instant(new.get('scoreUpdatedAt'))
    if not new_time:
        return old
    if not old_time:
        return new
    ranks = {PREFERRED: 4, '懂球帝': 3, '英超官方 FPL': 2, '365Scores': 1}
    old_rank, new_rank = (ranks.get(r.get('scoreProvider'), 0) for r in (old, new))
    gap = (new_time - old_time).total_seconds()
    if old_rank == new_rank:
        return new if gap >= 0 else old
    # Once the preferred feed is one poll behind, a fresh alternative can take over.
    if abs(gap) >= 45:
        return new if gap > 0 else old
    if (not phase(new) and {new.get('scoreProvider'), old.get('scoreProvider')} == {PREFERRED, '懂球帝'}
            and (old['homeGoals'], old['awayGoals']) != (new['homeGoals'], new['awayGoals'])):
        def minute(row):
            parsed = re.fullmatch(r"(\d{1,3})(?:\+(\d{1,2}))?['′]?", row.get('clock') or '')
            return int(parsed[1]) + int(parsed[2] or 0) if parsed else None
        early, late = minute(old), minute(new)
        if early is not None and late is not None and abs(early - late) >= 2:
            return new if late > early else old
    winner, other = (new, old) if new_rank > old_rank else (old, new)
    if (not phase(winner) and not winner.get('clock') and other.get('clock')
            and winner.get('scoreProvider') == '英超官方 FPL'
            and (winner['homeGoals'], winner['awayGoals']) == (other['homeGoals'], other['awayGoals'])):
        return {**winner, 'clock': other['clock'], 'status': other['status'], 'clockSource': other['scoreSource']}
    return winner


def dongqiudi(at):
    return dongqiudi_scores.collect(at, fetch, load(PUBLIC / 'daily-football.json').get('matches', []), include_board=True)


def score_key(row):
    key = key_for(row)
    if key or not row.get('competitionId'):
        return key
    kick = instant(row.get('kickoff'))
    teams = row.get('teams') or {}
    both = []
    for side in ('home', 'away'):
        team = teams.get(side) or {}
        name = team.get('originalName') or team.get('name') or row.get(side)
        if not isinstance(name, str) or not name.strip():
            return None
        both.append(name.strip().casefold())
    if kick:
        return 'competition-' + str(row['competitionId']), kick, *both


def gather(at=None):
    at = at or datetime.now(timezone.utc)
    earlier = load(PATH)
    retained = {score_key(r):r for r in earlier.get('rows',[]) if instant(r.get('kickoff')) and instant(r['kickoff'])>at-timedelta(days=35 if r.get('finished') else 3)}
    arrivals, failures = [], []
    # Retain final results by the source's event ID. Replace the live/future list
    # on a successful poll so withdrawn or rescheduled events do not linger.
    cutoff = (at - timedelta(days=30)).date().isoformat()
    fixtures = {r['id']:r for r in earlier.get('scoreboardFixtures', []) if r.get('day','') >= cutoff}
    with ThreadPoolExecutor(max_workers=4) as pool:
        pending = [(name,pool.submit(fn,at)) for name,fn in [('365Scores', scoreboard), ('FPL', official_epl), ('懂球帝', dongqiudi), (PREFERRED, macau_scores.collect)]]
        for name,job in pending:
            try:
                result = job.result()
                if name == '懂球帝' and isinstance(result, tuple):
                    result, board = result
                    if board:
                        fixtures = {key:r for key,r in fixtures.items() if r['finished']}
                    for item in board:
                        previous = fixtures.get(item['id'])
                        if not previous or item['finished']:
                            fixtures[item['id']] = item
                arrivals.append(result)
            except (OSError, ValueError, KeyError, TypeError) as error:
                failures.append(name + ': ' + type(error).__name__)
    if not arrivals:
        raise OSError('Live-score providers unavailable: ' + ', '.join(failures))
    for batch in arrivals:
        # Each provider must identify a fixture uniquely before any scores can be used.
        block = {}
        for row in batch:
            key = score_key(row)
            if key:
                block[key] = None if key in block else row
        for key,row in block.items():
            if row is None:
                continue
            retained[key] = choose_score(retained.get(key), row)
    value={'version':1,'checkedAt':at.isoformat(),'providersFailed':failures,'rows':list(retained.values()),'scoreboardFixtures':list(fixtures.values())}
    publish(PATH,value)
    return value


def overlay(rows, snapshot):
    scores = {score_key(r):r for r in snapshot.get('rows',[]) if score_key(r)}
    if not scores:
        return rows
    seen = {}
    for r in rows:
        k=score_key(r)
        if k in scores:
            seen[k]=seen.get(k,0)+1
    result=[]
    for row in rows:
        key=score_key(row)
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
