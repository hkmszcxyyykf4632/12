from copy import deepcopy
from datetime import datetime, timezone

from football import dongqiudi_lineups as lu
from football.match_research import lineup_diff


def sample():
    sides = [('home','team_A','homeCompetitor',528,'托特纳姆热刺','Tottenham'),('away','team_B','awayCompetitor',513,'阿森纳','Arsenal')]
    kick='2026-12-06T16:30:00+00:00'
    fx={'id':'dqd:54483716','competition':'英超','kickoff':kick,'teams':{}}
    row={'league':'epl','competition':'英超','kickoff':kick,'teams':{}}
    m={'id':'4483716','date_utc':'2026-12-06','time_utc':'16:30:00','suretime':'1','status':'Fixture','competition':{'short_name':'英超'}}
    pairs=[{} for _ in range(11)]
    game={'sportId':1,'competitionId':7,'statusGroup':2,'statusText':'Scheduled','startTime':kick,'members':[]}
    for side,key,club,num,name,en in sides:
        fx['teams'][side]={'label':name,'id':'dqd:'+str(num+50000000)}
        row['teams'][side]={'label':name,'name':'Tottenham Hotspur' if side=='home' else en,'id':str(num)}
        m[key]={'id':str(num),'name':name}
        ls=[]
        for n,pair in enumerate(pairs,1):
            pid=num*1000+n
            pair[key]={'person_id':pid,'person':f'{name}{n}','shirtnumber':str(n),'position':'后卫'}
            game['members'].append({'id':pid+10000000,'competitorId':num,'jerseyNumber':n})
            ls.append({'id':pid+10000000,'status':1,'statusText':'Starting'})
        game[club]={'id':num,'name':en,'lineups':{'status':'Confirmed','formation':'4-2-3-1','members':ls}}
    return fx,row,{'matchid':'4483716','match':m,'info':{'lineup':pairs}},game


def test_normal_match_page_and_independent_confirmed_sheets_agree():
    fx,row,d,g=sample()
    assert lu.find_fixture(row,[fx]) == fx
    assert lu.find_fixture(row,[fx,fx]) is None
    teams=lu.native_players(d,fx)
    assert lu.confirmed_shirts(g,row,teams) and teams['home']['formation']=='4-2-3-1'
    for where,field,value in [('awayCompetitor','status','NotConfirmed'),('homeCompetitor','status','Probable')]:
        other=deepcopy(g);other[where]['lineups'][field]=value
        assert not lu.confirmed_shirts(other,row,teams)
    other=deepcopy(g);other['members'][-1]['jerseyNumber']=90
    assert not lu.confirmed_shirts(other,row,teams)
    other=deepcopy(g);other['statusGroup']=3
    assert not lu.confirmed_shirts(other,row,teams)


def test_rejects_wrong_opponents_kickoff_duplicate_players_and_live_lineups():
    fx,row,d,g=sample()
    for field,value in [('status','Playing'),('time_utc','17:00:00'),('id','3')]:
        other=deepcopy(d);other['match'][field]=value
        assert lu.native_players(other,fx) is None
    other=deepcopy(d);other['info']['lineup'][1]['team_A']=other['info']['lineup'][0]['team_A']
    assert lu.native_players(other,fx) is None
    d['match']['team_B']['id']='899'
    assert lu.native_players(d,fx) is None


def test_expected_article_and_substitutes_cannot_verify_actual_starters():
    fx,row,d,g=sample();teams=lu.native_players(d,fx);names=[fx['teams'][s]['label'] for s in ('home','away')]
    title=' vs '.join(names)+' 首发阵容'
    lists=''.join('<h3>'+n+'</h3><ol>'+''.join(f"<li><b>{p['shirt']}</b>{p['name']}<em>后卫</em></li>" for p in teams[s]['players'])+'</ol>' for n,s in zip(names,('home','away')))
    html=f'<link rel="canonical" href="{lu.SHEETS}54483716"><h1>{title}</h1><section><h2>{title}</h2>{lists}</section>'
    assert lu.official_page(html,fx,teams)
    assert not lu.official_page(html.replace('首发阵容','预计首发阵容'),fx,teams)
    assert not lu.official_page(html.replace('<h2>'+title,'<h2>替补名单'),fx,teams)
    assert not lu.official_page(html.replace('阿森纳11','其他球员'),fx,teams)
    assert lineup_diff(teams['home'],{**teams['home'],'provider':'ESPN'})['status']!='available'

def test_missing_prior_opponent_does_not_discard_same_fixture_movement():
    from football.odds_signals import historical_quotes
    research={'teams':{'home':{'comparisons':{'headToHead':{'match':None}}}}}
    assert historical_quotes({},research,datetime.now(timezone.utc))==[]
