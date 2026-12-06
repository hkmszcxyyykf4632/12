import json
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from football import ai, evaluation
from football.analysis import Club, Match, MatchAnalysis, Probability


def report_at(kickoff):
    return MatchAnalysis(generatedAt='2026-11-15T00:00:00+00:00', dataUpdatedAt='2026-11-14T23:00:00+00:00',
                         liveUpdatedAt=None, team=Club(id=1, name='A', cn='甲队'), checklist=[],
                         match=Match(id='fixture-1', date=kickoff[:10], kickoff=kickoff, home='A', away='B',
                                     season='2026/27', competition='英超', finished=False))


def content():
    return {'pick':'H', 'summary':['主队是本场的首选方向。','主客场数据支持这一判断，关键球员首发情况值得留意。'],
            'details':[{'title':'关键资料', 'text':'主队主场样本与客队客场样本分别计算。'}]}


def test_short_output_contract_and_legacy_cache():
    valid=content()
    assert len(ai.AnalysisContent.model_validate(valid).summary)==2
    for changes in [{'summary':['只有一段']}, {'summary':['段落']*4}, {'summary':['字'*241,'另一段']},
                    {'summary':['第一行\n第二行','另一段']}, {'pick':'HD'}, {'details':[]}, {'thoughts':'private'}]:
        with pytest.raises(ValidationError):
            ai.AnalysisContent.model_validate({**valid, **changes})
    legacy=ai.AIResult(teamId=1,fixtureId='old',generatedAt='2026-01-01',snapshotAt='2026-01-01',
                       model='old-model',rulesVersion='old',text='历史文字')
    assert legacy.summary==[] and legacy.details==[] and legacy.pick is None
    assert 10000<=len(ai.analysis_rules())<=16000


def test_accuracy_empty_and_wilson_interval():
    assert evaluation.accuracy(0,0)['hitRate'] is None
    measured=evaluation.accuracy(38,100)
    assert measured['meetsPointTarget'] is True
    assert measured['interval95'][0]<0.38<measured['interval95'][1]
    assert evaluation.accuracy(0,10)['interval95'][0]==0
    assert evaluation.accuracy(10,10)['interval95'][1]==pytest.approx(1)


def test_backtest_blinds_scores_excludes_future_and_deduplicates(monkeypatch):
    rows=[Match(id=str(i),date=f'2026-10-{i+1:02}',home=f'A{i}',away=f'B{i}',homeGoals=2,awayGoals=1,
                finished=True,competition='英超',season='2025/26') for i in range(20)]
    rows.extend(Match(id=f'test{i}',date=f'2026-11-0{i+1}',home=f'C{i}',away=f'D{i}',homeGoals=h,awayGoals=a,
                      finished=True,competition='英超',season='2026/27') for i,(h,a) in enumerate([(2,1),(1,1),(0,1)]))
    seen=[]
    def baseline(prior,fixture):
        assert fixture.homeGoals is None and fixture.awayGoals is None and not fixture.finished
        assert all(row.date<fixture.date for row in prior)
        seen.append((fixture.id,len(prior)))
        return SimpleNamespace(probabilities=Probability(home=0.6,draw=0.25,away=0.15))
    monkeypatch.setattr(evaluation,'poisson_baseline',baseline)
    measured=evaluation.baseline_backtest(rows+[rows[-1]],'2026/27')
    assert measured['samples']==3 and measured['correct']==1
    assert measured['hitRate']==pytest.approx(1/3)
    assert measured['alwaysHomeHitRate']==measured['priorMajorityHitRate']==pytest.approx(1/3)
    assert seen==[('test0',20),('test1',21),('test2',22)]
    assert measured['brierScore']>0 and measured['logLoss']>0


def test_first_forecast_is_immutable_and_only_confirmed_results_settle(tmp_path,monkeypatch):
    monkeypatch.setattr(evaluation,'STATE',tmp_path)
    report=report_at('2026-11-20T20:00:00+00:00')
    assert evaluation.record_forecast(report,'H','model','v1','2026-11-19T10:00:00+00:00')
    assert not evaluation.record_forecast(report,'A','model','v2','2026-11-19T11:00:00+00:00')
    stored=json.loads(next((tmp_path/'forecasts').glob('*.json')).read_text())
    assert stored['pick']=='H' and stored['rulesVersion']=='v1'
    provisional=report.match.model_copy(update={'started':True,'homeGoals':2,'awayGoals':0})
    assert evaluation.prospective_results([provisional])['pending']==1
    settled=provisional.model_copy(update={'finished':True})
    measured=evaluation.prospective_results([settled,settled])
    assert measured['samples']==1 and measured['correct']==1 and measured['pending']==0
    assert not evaluation.record_forecast(report,'H','model','v1','2026-11-20T20:00:00+00:00')
    assert not evaluation.record_forecast(report,'H','model','v1','2026-11-19T10:00:00')



def test_team_brief_shows_verified_current_quote_and_preserves_frozen_bookmaker(monkeypatch, tmp_path):
    from football import football_forecasts as ff
    monkeypatch.setattr(ff,'STATE',tmp_path)
    stamp=datetime.now(timezone.utc)
    kickoff=(stamp+timedelta(hours=3)).isoformat()
    report=report_at(kickoff)
    quote={'provider':'澳门彩票有限公司','via':'official','fetchedAt':stamp.isoformat(), 'scope':'90-minute',
           'source':'https://www.macau-slot.com','market':'asian-handicap','phase':'latest','prices':{'H':1.99,'A':1.85},'line':-0.5}
    row={'id':'123','competitionId':'700','league':'epl','kickoff':kickoff,'state':'scheduled','quotes':[quote],
         'teams':{'home':{'name':'A','id':'1','label':'甲队'},'away':{'name':'B','id':'2'}}}
    monkeypatch.setattr(ff,'daily_rows',lambda:[row])
    current=ai.team_brief(report,'epl')
    assert '甲队让0.5球' in current.summary[0] and '澳门彩票' in current.summary[0]
    assert current.pick is None and '尚无已封存' in current.text
    monkeypatch.setattr(ff,'reports_for',lambda r,db:{'initial':{'issuedAt':stamp.isoformat(),'model':'old',
       'quote':{'provider':'DraftKings'},'summary':['当时封存的预测。']}})
    assert '初版赛前预测采用DraftKings' in ai.team_brief(report,'epl').text
    monkeypatch.setattr(ff,'daily_rows',lambda:[{**row,'kickoff':stamp.isoformat()}])
    assert ai.team_brief(report,'epl') is None
