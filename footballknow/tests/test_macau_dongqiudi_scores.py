from datetime import datetime, timedelta, timezone

from football import dongqiudi_scores as dqd, macau_scores as mc
from football.live_score_feed import choose_score, score_key

AT = datetime(2026, 12, 6, 15, 20, tzinfo=timezone.utc)
MATCH = {'league':'seriea', 'competition':'意甲', 'competitionId':'730', 'kickoff':'2026-12-06T14:00:00Z',
         'teams':{'home':{'name':'Lazio','label':'拉齐奥'},'away':{'name':'Atalanta','label':'亚特兰大'}}}
MACAU = {'ev_id':'123','start_time':'2026-12-06 22:00:00','stage':'N','state':'2','bdSportId':'1','num_sessions':'2',
         'translateName':{'eventType':{'EN':'Italy Serie A'},'homeTeam':{'EN':'Lazio'},'awayTeam':{'EN':'Atalanta'}},
         'minutes':'62','result':'2|2','home_score':'2','away_score':'2'}
DQ = {'relate_type':'match','match_id':'54471028','date_utc':'2026-12-06','time_utc':'14:00:00',
      'competition_name':'意甲','team_A_name':'拉齐奥','team_B_name':'亚特兰大','status':'Playing','minute_period':'2H',
      'minute':'62','fs_A':'2','fs_B':'2','timestamp':str(int(AT.timestamp()))}


def test_macau_uses_confirmed_regulation_score_and_half_time():
    score = mc.parse_event(MACAU, AT, AT)
    assert (score['homeGoals'], score['awayGoals'], score['clock']) == (2, 2, "62'")
    assert mc.parse_event({**MACAU,'state':'H','minutes':'3'}, AT, AT)['clock'] == ''
    for bad in ({'state':'-'},{'stage':'P'},{'result':'-'},{'away_score':'3'},{'num_sessions':'4'}):
        assert mc.parse_event({**MACAU,**bad}, AT, AT) is None
    assert mc.parse_event({**MACAU,'state':'F'}, AT, AT)['provisional']
    assert mc.parse_event({**MACAU,'state':'F','result_conf':'Y'}, AT, AT)['finished']


def test_dongqiudi_joins_only_unique_confirmed_fixture():
    index = dqd.index_rows([MATCH])
    row = dqd.parse_event(DQ, index, AT, AT)
    assert score_key(row) == score_key(MATCH)
    assert row['scoreSource'].endswith('/54471028') and row['scoreProvider'] == '懂球帝'
    for bad in ({'competition_name':'意乙'},{'team_A_name':'亚特兰大'},{'time_utc':'14:01:00'},
                {'status':'Fixture'},{'minute_period':'ET'},{'ps_A':'1'},{'fs_A':''}):
        assert dqd.parse_event({**DQ,**bad}, index, AT, AT) is None
    assert dqd.parse_event(DQ, dqd.index_rows([MATCH, MATCH]), AT, AT) is None
    assert dqd.parse_event(DQ, index, AT+timedelta(minutes=4), AT+timedelta(minutes=4)) is None
    assert dqd.parse_event({**DQ,'minute_period':'HT'}, index, AT+timedelta(minutes=4), AT+timedelta(minutes=4))['status'] == '中场休息'
    assert dqd.parse_event({**DQ,'status':'Played','minute_period':'FT'}, index, AT, AT)['finished']
    extra = {**MATCH, 'league':None, 'competitionId':'999'}
    assert score_key(extra) == score_key({**row,'league':None,'competitionId':'999'})


def test_recent_macau_preferred_stalled_source_replaced_and_var_allowed():
    m = mc.parse_event(MACAU, AT, AT)
    d = dqd.parse_event(DQ, dqd.index_rows([MATCH]), AT, AT)
    assert choose_score(m,d) == choose_score(d,m) == m
    updated = {**d, 'homeGoals':3, 'scoreUpdatedAt':(AT+timedelta(seconds=48)).isoformat()}
    assert choose_score(m,updated) == updated
    correction = {**m, 'scoreUpdatedAt':(AT+timedelta(seconds=53)).isoformat()}
    assert choose_score(updated, correction)['homeGoals'] == 2
    final = {**d,'finished':True}
    assert choose_score(final,correction) == final


def test_one_board_can_show_a_new_goal_before_the_other():
    m = mc.parse_event(MACAU, AT, AT)
    d = {**dqd.parse_event(DQ, dqd.index_rows([MATCH]), AT, AT), 'clock':"65'", 'awayGoals':3}
    assert choose_score(m, d) == choose_score(d, m) == d
