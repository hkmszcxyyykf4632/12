import copy
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from football import macau_odds as macau
from football.files import publish

AT = datetime(2026, 12, 6, 4, 53, 28, tzinfo=timezone.utc)
RAW = json.loads((Path(__file__).parent / 'fixtures/macau-official.json').read_text('utf-8'))


def fetcher(path, payload):
    if path == macau.DIRECTORY:
        assert payload == {}
        return copy.deepcopy(RAW['directory'])
    assert path == macau.MARKETS
    assert payload == {'events': '2068079960839356418'}
    return copy.deepcopy(RAW['markets'])


def daily():
    return {'id': '401879212', 'league': 'epl', 'competitionId': '700',
            'kickoff': '2026-12-06T14:00:00+00:00', 'state': 'scheduled',
            'started': False, 'finished': False,
            'teams': {'home': {'id': '368', 'name': 'Everton', 'originalName': 'Everton'},
                      'away': {'id': '370', 'name': 'Fulham', 'originalName': 'Fulham'}}, 'quotes': []}


def test_official_snapshot_selects_main_full_time_markets_not_alternate_lines():
    snapshot = macau.collect(fetcher, AT)
    quotes = snapshot['events'][0]['quotes']
    assert len(quotes) == 3
    assert quotes[0]['line'] == -.25 and quotes[0]['prices'] == {'H': 2.03, 'A': 1.81}
    assert quotes[1]['line'] == 2.5 and set(quotes[1]['prices']) == {'O', 'U'}
    assert set(quotes[2]['prices']) == {'H', 'D', 'A'}
    assert all(q['phase'] == 'latest' and q['quotedAt'] is None and not q['inPlay'] for q in quotes)
    assert snapshot['events'][0]['kickoff'] == '2026-12-06T14:00:00+00:00'


@pytest.mark.parametrize('value,expected', [('0/-0.5', -.25), ('+0.5/+1', .75), ('2/2.5', 2.25), ('0', 0), ('1/3', None), ('nan', None), ('0.25', None)])
def test_split_handicaps(value, expected):
    assert macau.handicap(value) == expected


@pytest.mark.parametrize('change', [{'status': 'S'}, {'displayed': 'N'}, {'is_current': '0'},
                                   {'hilo_type': '1'}, {'time_type_id': 'firsthalf'}, {'settled': 'Y'}])
def test_suspended_alternate_and_non_full_time_markets_are_rejected(change):
    raw = copy.deepcopy(RAW['markets']['data'][0])
    raw['markets'] = [{**raw['markets'][0], **change}]
    fixture = macau.parse_fixture(RAW['directory']['data']['events'][0], AT)
    assert macau.parse_markets(raw, fixture, AT, '') == []


def test_duplicate_main_market_and_invalid_prices_are_not_chosen_arbitrarily():
    raw = copy.deepcopy(RAW['markets']['data'][0]);raw['markets'] = [raw['markets'][0]] * 2
    fixture = macau.parse_fixture(RAW['directory']['data']['events'][0], AT)
    assert macau.parse_markets(raw, fixture, AT, '') == []
    raw['markets'] = [raw['markets'][0]];raw['markets'][0]['outcomes'][0]['rate'] = 'NaN'
    assert macau.parse_markets(raw, fixture, AT, '') == []


def test_identity_requires_same_league_home_away_and_exact_kickoff():
    snapshot = macau.collect(fetcher, AT);row = daily()
    assert len(macau.overlay_rows([row], snapshot, AT)[0]['quotes']) == 3
    assert row['quotes'] == []
    for wrong in [{**row, 'league': 'ucl'}, {**row, 'kickoff': '2026-12-06T14:05:00Z'},
                  {**row, 'teams': {'home': row['teams']['away'], 'away': row['teams']['home']}}]:
        assert macau.overlay_rows([wrong], snapshot, AT)[0]['quotes'] == []
    snapshot['events'] *= 2
    assert macau.overlay_rows([row], snapshot, AT)[0]['quotes'] == []


def test_expired_suspended_market_is_not_relabelled_fresh_and_sealed_history_is_retained():
    snapshot = macau.collect(fetcher, AT);row = macau.overlay_rows([daily()], snapshot, AT)[0]
    assert macau.overlay_rows([row], snapshot, AT + timedelta(minutes=16))[0]['quotes'] == []
    empty = {**snapshot, 'events': []}
    assert macau.overlay_rows([row], empty, AT)[0]['quotes'] == []
    finished = {**row, 'finished': True, 'started': True}
    assert macau.overlay_rows([finished], empty, AT)[0]['quotes'] == row['quotes']


def test_source_clock_must_be_fresh_and_fixture_not_in_play():
    with pytest.raises(ValueError): macau.collect(fetcher, AT + timedelta(hours=1))
    event = copy.deepcopy(RAW['directory']['data']['events'][0]);event['currentState'] = '1'
    assert macau.parse_fixture(event, AT) is None


def test_failed_refresh_keeps_last_success_time(tmp_path, monkeypatch):
    monkeypatch.setattr(macau, 'PUBLIC', tmp_path)
    old = macau.collect(fetcher, AT);publish(tmp_path / 'macau-odds.json', old)
    def broken(*args): raise OSError('upstream unavailable')
    with pytest.raises(OSError): macau.refresh(broken, AT + timedelta(minutes=2))
    assert macau.read_snapshot() == old
    status = json.loads((tmp_path / 'macau-odds-status.json').read_text('utf-8'))
    assert status['ok'] is False and status['updatedAt'] == old['updatedAt']


def test_read_views_join_fresh_odds_without_rewriting_failed_score_snapshot(tmp_path, monkeypatch):
    monkeypatch.setattr(macau, 'PUBLIC', tmp_path)
    row = daily()
    previous = {'version': 1, 'updatedAt': '2026-12-02T00:00:00Z', 'errors': ['score feed failed'], 'matches': [row]}
    publish(tmp_path / 'daily-football.json', previous)
    publish(tmp_path / 'macau-odds.json', macau.collect(fetcher, AT))
    fixture = {'id': 'local-one', 'home': 'Everton', 'away': 'Fulham', 'kickoff': row['kickoff']}
    publish(tmp_path / 'data.json', {'season': '2026/27', 'matches': [fixture]})
    result = macau.daily_snapshot(AT)
    assert len(result['matches'][0]['quotes']) == 3
    assert result['updatedAt'] == previous['updatedAt']
    assert result['errors'] == previous['errors']
    assert json.loads((tmp_path / 'daily-football.json').read_text('utf-8')) == previous
    markets = macau.league_snapshot('epl', AT)
    assert len(markets['matches']['local-one']) == 3
    assert markets.get('updatedAt') is None
    assert macau.league_snapshot('epl', AT + timedelta(minutes=16))['matches']['local-one'] == []
