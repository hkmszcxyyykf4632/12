"""Late-arriving odds may select an existing forecast, never rewrite it."""
import copy
import json
import sqlite3
from datetime import datetime, timedelta, timezone

import pytest
from football import recommendation_candidates as candidates, recommendations, racing_statistics
from football.racing import race_url

AT = datetime(2026, 12, 1, 10, 0, tzinfo=timezone.utc)
RACE = '2026-12-02-HV-1'


@pytest.fixture
def saved(tmp_path, monkeypatch):
    state, public = tmp_path / 'state', tmp_path / 'public'
    state.mkdir(); folder = public / 'racing' / 'races'; folder.mkdir(parents=True)
    for module in (candidates, recommendations, racing_statistics):
        monkeypatch.setattr(module, 'STATE', state)
    monkeypatch.setattr(candidates, 'PUBLIC', public)
    monkeypatch.setattr(racing_statistics, 'FOLDER', public / 'racing')
    off = AT + timedelta(days=1, minutes=40)
    issued = AT - timedelta(hours=18)
    horses = [{'id': f'HK_2024_K00{i}', 'number': str(i), 'name': f'马{i}'} for i in range(1, 4)]
    original = {'pick': horses[0]['id'], 'shortlist': [h['id'] for h in horses],
        'runnerSnapshot': horses, 'marketSnapshot': {'raceId': RACE, 'offTime': off.isoformat(), 'pools': []},
        'profileCoverage': {'available': 3, 'total': 3}, 'summary': ['原预测摘要'],
        'preparationSnapshot': {'runners': [{'horseId': horses[0]['id'], 'known': True}]}}
    database = state / 'racing-analysis.sqlite3'
    raw = json.dumps(original)
    with sqlite3.connect(database) as db:
        db.execute('CREATE TABLE reports(race_id TEXT, phase TEXT, issued_at TEXT, content TEXT)')
        db.execute('INSERT INTO reports VALUES(?,?,?,?)', (RACE, 'pre', issued.isoformat(), raw))
    race = {'id': RACE, 'date': '2026-12-02', 'course': 'HV', 'courseName': '跑马地', 'raceNo': 1,
        'offTime': off.isoformat(), 'status': 'scheduled', 'entries': copy.deepcopy(horses), 'source': race_url(RACE),
        'pools': [{'type': 'WIN', 'sellStatus': 'START_SELL', 'checkedAt': (AT-timedelta(seconds=10)).isoformat(),
            'sourceUpdatedAt': (AT-timedelta(minutes=1)).isoformat(),
            'quotes': [{'combination': str(i+1), 'value': str(value)} for i, value in enumerate([5, 3, 9])]}]}
    path = folder / (RACE+'.json')
    path.write_text(json.dumps(race), encoding='utf8')
    return {'race': race, 'path': path, 'database': database, 'raw': raw, 'issued': issued}


def test_later_odds_unlock_selection_without_changing_prediction(saved):
    before = saved['database'].read_bytes()
    chosen = candidates.racing_candidates(AT)
    assert len(chosen) == 1
    c = chosen[0]
    assert c.issuedAt == saved['issued'] and c.summary == ['原预测摘要']
    assert c.selectionMarket['asOf'] == AT.isoformat()
    assert c.selectionMarket['pools'][0]['quotes'][0]['horses'][0]['id'] == c.receipt['pick']
    assert saved['database'].read_bytes() == before
    assert recommendations.publish_candidates(chosen, AT) == 1
    assert recommendations.publish_candidates(chosen, AT+timedelta(minutes=1)) == 0
    record = recommendations.read_recommendations()['records'][0]
    assert record['selectionMarket'] == c.selectionMarket
    assert record['publishedAt'] == AT.isoformat()
    assert datetime.fromisoformat(record['issuedAt'].replace('Z', '+00:00')) == saved['issued']
    assert saved['database'].read_bytes() == before


@pytest.mark.parametrize('invalid', ['absent', 'stale', 'retained', 'future-check', 'future-source',
    'wrong-source', 'wrong-id', 'wrong-off', 'wrong-pool', 'closed', 'finished', 'provisional',
    'withdrawn', 'unknown-horse', 'placeholder', 'incomplete', 'non-numeric'])
def test_invalid_current_quotes_never_fall_back_to_a_sealed_old_quote(saved, invalid):
    race = saved['race']; pool = race['pools'][0]
    if invalid == 'absent': race['pools'] = []
    elif invalid == 'stale': pool['checkedAt'] = (AT-timedelta(minutes=5)).isoformat(); pool['sourceUpdatedAt'] = (AT-timedelta(minutes=6)).isoformat()
    elif invalid == 'retained': pool['quoteRetained'] = True
    elif invalid == 'future-check': pool['checkedAt'] = (AT+timedelta(seconds=1)).isoformat()
    elif invalid == 'future-source': pool['sourceUpdatedAt'] = (AT+timedelta(seconds=1)).isoformat()
    elif invalid == 'wrong-source': race['source'] = race_url('2026-12-02-HV-2')
    elif invalid == 'wrong-id': race['id'] = '2026-12-02-HV-2'
    elif invalid == 'wrong-off': race['offTime'] = (AT+timedelta(days=2)).isoformat()
    elif invalid == 'wrong-pool': pool['raceId'] = '2026-12-02-HV-2'
    elif invalid == 'closed': pool['sellStatus'] = 'STOP_SELL'
    elif invalid in ('finished', 'provisional'): race['status'] = invalid
    elif invalid == 'withdrawn': race['entries'][0]['withdrawn'] = True
    elif invalid == 'unknown-horse': pool['quotes'][0]['combination'] = '12'
    elif invalid == 'placeholder': pool['quotes'][0]['value'] = '999'
    elif invalid == 'incomplete': pool['quotes'].pop()
    else: pool['quotes'][0]['value'] = 'NaN'
    saved['path'].write_text(json.dumps(race), encoding='utf8')
    # Even a previously valid quote cannot override unavailable or invalid current evidence.
    original = json.loads(saved['raw'])
    original['marketSnapshot']['pools'] = [{'type': 'WIN', 'quotes': [{'value': '2', 'horses': [{'id': original['pick']}]}]}]
    with sqlite3.connect(saved['database']) as db:
        db.execute('UPDATE reports SET content=?', (json.dumps(original),))
    assert candidates.racing_candidates(AT) == []


def test_no_recommendation_at_off_time(saved):
    assert candidates.racing_candidates(datetime.fromisoformat(saved['race']['offTime'])) == []
