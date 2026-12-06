"""Read Dongqiudi match lineups and distinguish team sheets from predicted elevens."""
import json
import re
from datetime import datetime, timedelta, timezone
from html import unescape
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from .dongqiudi_scores import TEAM_LABELS, event_time
from .files import PUBLIC, STATE, USER_AGENT, publish, read_json
from .live_score_feed import BOARD, LEAGUES, fetch
from .macau_odds import key_for, timestamp

LINEUPS = 'https://api.dongqiudi.com/mobile/match/lineup/'
SHEETS = 'https://m.dongqiudi.com/zhanbao/shoufa/'
GAME = 'https://webws.365scores.com/web/game/?'
SIDES = (('home', 'team_A', 'homeCompetitor'), ('away', 'team_B', 'awayCompetitor'))
LABELS = {**TEAM_LABELS, '艾禾斯堡':'埃尔沃斯贝格'}
ENGLISH = {'Tottenham':'Tottenham Hotspur','SV 07 Elversberg':'SV Elversberg'}
HK = timezone(timedelta(hours=8))


def saved(path):
    try:
        return read_json(path)
    except (OSError, ValueError):
        return {}


def same_names(a, b):
    return LABELS.get(a, a) == LABELS.get(b, b)


def find_fixture(row, fixtures):
    hits = [m for m in fixtures if re.fullmatch(r'dqd:[1-9]\d{0,13}', str(m.get('id', '')))
            and m.get('competition') == row.get('competition') and timestamp(m.get('kickoff')) == timestamp(row['kickoff'])
            and all(same_names(m['teams'][s]['label'], row['teams'][s]['label']) for s, _, _ in SIDES)]
    return hits[0] if len(hits) == 1 else None


def native_id_matches(native, board):
    a, b = str(native), str(board).removeprefix('dqd:')
    return a.isdecimal() and b.isdecimal() and (int(a) == int(b) or int(a) + 50000000 == int(b))


def native_players(raw, fixture):
    m = raw.get('match') or {}
    if (not native_id_matches(m.get('id'), fixture['id']) or str(raw.get('matchid')) != str(m.get('id'))
            or event_time(m) != timestamp(fixture['kickoff']) or m.get('competition', {}).get('short_name') != fixture['competition']
            or str(m.get('suretime')) != '1' or m.get('status') != 'Fixture'):
        return None
    info = raw.get('info') or {}
    teams = {}
    for side, key, _ in SIDES:
        actual = m.get(key) or {}
        if not native_id_matches(actual.get('id'),fixture['teams'][side]['id']) or not same_names(actual.get('name'),fixture['teams'][side]['label']):
            return None
        players = []
        for pair in info.get('lineup') or []:
            p = pair.get(key) or {}
            ident, name, shirt = str(p.get('person_id','')), str(p.get('person') or '').strip(), str(p.get('shirtnumber',''))
            if not ident.isdecimal() or int(ident)<=0 or not name or not shirt.isdecimal() or not 0 < int(shirt) <= 99:
                return None
            players.append({'id':'dqd:'+ident,'name':name,'mandarin':name,'shirt':str(int(shirt)),'position':str(p.get('position') or '')[:30]})
        if len(players)!=11 or len({p['id'] for p in players})!=11 or len({p['shirt'] for p in players})!=11:
            return None
        teams[side]={'confirmed':True,'players':players,'formation':'','provider':'懂球帝','source':LINEUPS+fixture['id'][4:]}
    if {p['id'] for p in teams['home']['players']} & {p['id'] for p in teams['away']['players']}:
        return None
    return teams


def game_key(g):
    league = LEAGUES.get(g.get('competitionId'))
    if g.get('sportId')!=1 or not league or g.get('isHomeAwayInverted'):
        return None
    names = {s: (g.get(key) or {}).get('name') for s, _, key in SIDES}
    return key_for({'league':league,'kickoff':g.get('startTime'),**{s:ENGLISH.get(v,v) for s,v in names.items()}})


def confirmed_shirts(game, row, teams):
    if game_key(game)!=key_for(row) or game.get('statusGroup') != 2 or game.get('statusText') != 'Scheduled':
        return False
    members={p['id']:p for p in game.get('members',[]) if p.get('id')}
    formations={}
    for side, _, key in SIDES:
        club=game.get(key) or {}
        lineup=club.get('lineups') or {}
        if lineup.get('status')!='Confirmed':
            return False
        starters=[members.get(p.get('id'),{}) for p in lineup.get('members',[]) if p.get('statusText')=='Starting' and p.get('status')==1]
        if len(starters)!=11 or any(p.get('competitorId')!=club.get('id') for p in starters):
            return False
        if {str(p.get('jerseyNumber')) for p in starters}!={p['shirt'] for p in teams[side]['players']}:
            return False
        formations[side]=str(lineup.get('formation') or '')
    for side in formations:
        teams[side]['formation']=formations[side]
    return True


def official_page(text, fixture, teams):
    ident=fixture['id'][4:]
    if not re.search(r'<link\s+rel="canonical"\s+href="'+re.escape(SHEETS+ident)+r'"',text):
        return False
    home, away = (fixture['teams'][side]['label'] for side,_,_ in SIDES)
    heading = re.search(r'<h1\b[^>]*>([^<]+)</h1>',text)
    # The site's predicted lineups also contain eleven players and shirt numbers.
    if not heading or unescape(heading[1]).strip()!=f'{home} vs {away} 首发阵容':
        return False
    for section in re.findall(r'<section\b[^>]*>(.*?)</section>',text,re.S):
        if not re.search(r'<h2\b[^>]*>'+re.escape(heading[1])+r'</h2>',section):
            continue
        groups=re.findall(r'<h3>([^<]+)</h3>\s*<ol>(.*?)</ol>',section,re.S)
        if len(groups)!=2:return False
        for (label, listing),(side,_,_) in zip(groups,SIDES):
            if not same_names(unescape(label),fixture['teams'][side]['label']):return False
            players=re.findall(r'<li><b>(\d+)</b>([^<>]+)<em>',listing)
            if len(players)!=11 or {(str(int(n)),unescape(name).strip()) for n,name in players}!={(p['shirt'],p['name']) for p in teams[side]['players']}:
                return False
        return True
    return False


def verified_by(row,fixture,teams,at):
    day=at.astimezone(HK).date().isoformat()
    path=STATE/'lineup-checks'/('365-'+day+'.json')
    board=saved(path)
    if not timestamp(board.get('checkedAt')) or not timedelta(0)<=at-timestamp(board['checkedAt'])<timedelta(seconds=50):
        query={'appTypeId':5,'langId':1,'timezoneName':'UTC','competitions':','.join(map(str,LEAGUES)),
               'startDate':(at-timedelta(hours=2)).strftime('%d/%m/%Y'),'endDate':(at+timedelta(hours=3)).strftime('%d/%m/%Y')}
        data, checked=fetch(BOARD+'?'+urlencode(query))
        board={'checkedAt':checked,'games':[{k:g.get(k) for k in ('id','competitionId','sportId','isHomeAwayInverted','startTime','homeCompetitor','awayCompetitor')} for g in data.get('games',[])]}
        publish(path,board)
    hits=[g for g in board.get('games',[]) if game_key(g)==key_for(row)]
    if len(hits)==1 and str(hits[0].get('id')).isdecimal():
        url=GAME+urlencode({'appTypeId':5,'langId':1,'timezoneName':'UTC','gameId':hits[0]['id']})
        data,stamp=fetch(url)
        game=data.get('game') or {}
        if str(game.get('id'))==str(hits[0]['id']) and confirmed_shirts(game,row,teams):
            return url,stamp
    return None


def capture(row, at):
    kick=timestamp(row.get('kickoff'))
    if not kick or not at<kick<=at+timedelta(hours=2) or row.get('started') or row.get('finished'):
        return {}
    receipt_path=PUBLIC/'daily-lineups'/(row['id']+'.json')
    old=saved(receipt_path)
    team_ids={s:str(row['teams'][s]['id']) for s,_,_ in SIDES}
    if old.get('eventId')!=row['id'] or timestamp(old.get('kickoff'))!=kick or old.get('teamIds')!=team_ids:
        old={}
    if timestamp(old.get('checkedAt')) and timedelta(0)<=at-timestamp(old['checkedAt'])<timedelta(seconds=50):
        return old
    fx=find_fixture(row,saved(PUBLIC/'live-score-updates.json').get('scoreboardFixtures',[]))
    if not fx:return old
    receipt={'eventId':row['id'],'kickoff':row['kickoff'],'teamIds':team_ids,'checkedAt':at.isoformat(),
             'state':'unconfirmed','source':LINEUPS+fx['id'][4:],'provider':'懂球帝'}
    try:
        data,stamp=fetch(receipt['source'])
        teams=native_players(data,fx)
        if teams:
            try:
                verification=verified_by(row,fx,teams,at)
            except (OSError,ValueError,KeyError,TypeError):
                verification=None
            if not verification:
                url=SHEETS+fx['id'][4:]
                with urlopen(Request(url,headers={'User-Agent':'Mozilla/5.0 (compatible; FootballKnow/2.0)','Accept':'text/html'}),timeout=5) as response:
                    raw=response.read(500001)
                    if len(raw)<=500000 and official_page(raw.decode('utf8'),fx,teams):
                        verification=url,stamp
            if verification:
                captured=datetime.now(timezone.utc)
                if captured>=kick:return old
                receipt.update(state='confirmed',capturedAt=captured.isoformat(),sourceObservedAt=stamp,
                               verification=verification[0],teams=teams)
        # An observed withdrawal of a previously verified lineup must not be treated as fresh confirmation.
        if not teams and data.get('match',{}).get('status') not in ('Fixture',None):
            return old
    except (OSError,ValueError,KeyError,TypeError):
        if old.get('state')=='confirmed':return old
        receipt['state']='unavailable'
    publish(receipt_path,receipt)
    return receipt
