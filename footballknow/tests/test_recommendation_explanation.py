from copy import deepcopy
from datetime import timedelta
import json
import sqlite3
from types import SimpleNamespace

from football import recommendations as rec
from football.recommendation_explanation import explain, loss_condition
from test_recommendations_qa import candidate, AT


def sample():
    q = {'provider': 'DraftKings', 'market': 'asian-handicap', 'line': -2.5, 'prices': {'H': 1.8, 'A': 1.91}}
    return {'model': 'fengyi-odds-change-v1', 'issuedAt': AT.isoformat(), 'quote': q,
            'oddsSignal': {'basis': 'opening', 'before': {**q, 'prices': {'H': 1.6, 'A': 2.0}}, 'after': q},
            'lineupsConfirmed': False, 'details': [{'title': '阵容与往绩', 'text': '甲队近10场8胜，乙队连续3负。'}]}


def receipt():
    return {'home': '甲队', 'away': '乙队', 'line': -2.5, 'asianSide': 'A', 'scoreCandidates': [[3, 1], [2, 1]]}


def test_plain_explanation_exposes_source_and_actual_losing_margin_without_claiming_causes():
    report, ticket = sample(), receipt()
    before = deepcopy(report)
    result = explain(report, ticket)
    text = '\n'.join(s['text'] for s in result['sections'])
    assert '乙队赔率2.00→1.91' in text
    assert '乙队输3球或以上就输盘' in text
    assert '没有核实这次变盘的原因' in text
    assert '去水' not in text and '半球以内' not in text
    assert result['matchesRequiredProvider'] is False
    assert result['form'] == report['details'][0]['text']
    assert report == before
    for key in ('actual', 'asianResult', 'exactHit'):
        ticket[key] = [4, 1] if key == 'actual' else 'changed'
    assert explain(report, ticket) == result  # No retrospective outcome changes the explanation.


def test_risk_text_handles_push_and_quarter_lines():
    assert loss_condition('甲队', -.5) == '甲队至少赢1球才赢盘；打平或输球都输盘。'
    assert '输半注' in loss_condition('甲队', -.25)
    assert '只赢半注' in loss_condition('甲队', -.75)
    assert '退回本金' in loss_condition('甲队', -1)
    assert '输半注' in loss_condition('甲队', .75)
    assert '打平只赢半注' in loss_condition('甲队', .25)


def test_non_macau_candidate_cannot_be_newly_published(tmp_path, monkeypatch):
    monkeypatch.setattr(rec, 'STATE', tmp_path)
    c = candidate('secondary').model_copy(update={'receipt': {'status': 'pending', 'provider': 'DraftKings'}})
    assert rec.publish_candidates([c], AT) == 0


def test_historical_explanation_uses_exact_selected_stage_and_issue_time(tmp_path, monkeypatch):
    monkeypatch.setattr(rec, 'STATE', tmp_path)
    c = candidate('one').model_copy(update={'receipt': {**receipt(), 'status': 'pending', 'provider': '澳门彩票有限公司'}})
    assert rec.publish_candidates([c], AT) == 1
    report = {**sample(), 'issuedAt': c.issuedAt.isoformat()}
    report['quote']['provider'] = '澳门彩票有限公司'
    with sqlite3.connect(tmp_path/'football-forecasts.sqlite3') as db:
        db.execute('CREATE TABLE forecasts (identity TEXT,stage TEXT,issued_at TEXT,content TEXT)')
        db.execute('INSERT INTO forecasts VALUES (?,?,?,?)', (c.identity, c.stage, c.issuedAt.isoformat(), json.dumps(report)))
        db.execute('INSERT INTO forecasts VALUES (?,?,?,?)', (c.identity, 'final', AT.isoformat(), json.dumps({**report, 'issuedAt': AT.isoformat(), 'details': [{'title': '阵容与往绩', 'text': 'Later facts'}]})))
    monkeypatch.setattr(rec, 'football_statistics', lambda: SimpleNamespace(records=[]))
    monkeypatch.setattr(rec, 'racing_statistics', lambda: SimpleNamespace(records=[]))
    result = rec.read_recommendations()['records'][0]
    assert result['explanation']['form'] == report['details'][0]['text']
    assert 'Later facts' not in str(result)
    assert result['receipt']['scoreCandidates'] == receipt()['scoreCandidates']


def test_macau_source_is_not_mislabelled_when_comparison_is_missing():
    report = sample()
    report['quote']['provider'] = '澳门彩票有限公司'
    report.pop('oddsSignal')
    result = explain(report, receipt())
    assert result['matchesRequiredProvider'] is True
    assert result['comparablePreferredSignal'] is False
