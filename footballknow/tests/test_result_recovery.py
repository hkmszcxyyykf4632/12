from copy import deepcopy
from datetime import datetime, timedelta, timezone
from urllib.error import HTTPError

import pytest
from football import football_rounds as rounds
from football.files import publish


def entry(**extra):
    return rounds.RoundEntry(id='r1', league='epl', season='2026/27', round=13,
        home='Bournemouth', away='Brighton and Hove Albion', date='2026-12-02',
        status='FT', source='https://www.thesportsdb.com/api/v1/json/123/eventsround.php?id=4328&r=13&s=2026-2027',
        kickoff='2026-12-02T20:15:00+00:00', homeGoals=0, awayGoals=0,
        updatedAt='2026-12-03T09:00:00+00:00').model_copy(update=extra)


def daily():
    return dict(id='123', league='epl', kickoff=entry().kickoff, state='scheduled',
        started=False, finished=False, updatedAt='2026-12-02T17:00:00+00:00',
        source='https://www.espn.com/soccer/match/_/gameId/123', quotes=[{'line': -.5}],
        teams={'home': {'name': 'Bournemouth', 'id': '1', 'goals': None},
               'away': {'name': 'Brighton', 'id': '2', 'goals': None}})


def test_confirmed_zero_score_and_source_alias_recover_without_changing_pregame_quotes():
    original = daily(); rows = [deepcopy(original)]
    assert rounds.recover_daily_results(rows, [entry()]) == 1
    assert rows[0]['finished'] and rows[0]['teams']['home']['goals'] == 0
    assert rows[0]['teams']['away']['goals'] == 0
    assert rows[0]['quotes'] == original['quotes']
    assert rows[0]['updatedAt'] == original['updatedAt']
    assert rows[0]['scoreSource'] == entry().source
    assert rounds.recover_daily_results(rows, [entry()]) == 0


@pytest.mark.parametrize('change', [
    {'status': 'AET'}, {'status': 'PEN'}, {'status': 'NS'}, {'homeGoals': None},
    {'kickoff': '2026-12-02T19:15:00+00:00'}, {'away': 'Arsenal'},
    {'league': 'laliga'}, {'season': '2025/26'}, {'updatedAt': '2026-12-02T19:00:00+00:00'},
    {'kickoff': ''}, {'source': ''},
])
def test_uncertain_or_different_fixture_cannot_settle(change):
    rows = [daily()]
    assert rounds.recover_daily_results(rows, [entry(**change)]) == 0
    assert not rows[0]['finished']


def test_duplicate_or_existing_result_or_postponement_is_not_overwritten():
    rows = [daily()]
    assert rounds.recover_daily_results(rows, [entry(), entry(id='r2')]) == 0
    for change in [{'finished': True}, {'state': 'postponed'}, {'state': 'cancelled'}]:
        rows = [{**daily(), **change}]
        assert rounds.recover_daily_results(rows, [entry()]) == 0


def test_failed_round_request_does_not_block_next_source(tmp_path, monkeypatch):
    monkeypatch.setattr(rounds, 'PUBLIC', tmp_path)
    monkeypatch.setattr(rounds, 'sleep', lambda _: None)
    calls = []
    def fetch(url):
        calls.append(url)
        if len(calls) == 1:
            raise HTTPError(url, 403, 'Forbidden', {}, None)
        return {'events': []}
    monkeypatch.setattr(rounds, 'fetch_json', fetch)
    assert rounds.refresh(limit=2) == 1
    assert len(calls) == 2
    assert len(rounds.load(tmp_path/'football-rounds.json')['errors']) == 1


def test_recent_unmapped_match_is_looked_up_by_date_not_guessed_round(tmp_path, monkeypatch):
    monkeypatch.setattr(rounds, 'PUBLIC', tmp_path)
    at = datetime.now(timezone.utc)
    kickoff = at - timedelta(days=1)
    year = kickoff.year if kickoff.month >= 7 else kickoff.year - 1
    row = daily(); row['kickoff'] = kickoff.isoformat()
    publish(tmp_path/'daily-football.json', {'matches': [row]})
    urls = []
    def fetch(url):
        urls.append(url)
        return {'event': [{'idEvent': 'r1', 'idLeague': '4328', 'strSeason': f'{year}-{year+1}',
            'intRound': '23', 'strHomeTeam': 'Bournemouth', 'strAwayTeam': 'Brighton and Hove Albion',
            'dateEvent': kickoff.date().isoformat(), 'strTimestamp': kickoff.replace(tzinfo=None).isoformat(),
            'strStatus': 'FT', 'intHomeScore': '0', 'intAwayScore': '0'}]}
    monkeypatch.setattr(rounds, 'fetch_json', fetch)
    rounds.refresh(limit=1)
    assert 'searchevents.php?' in urls[0]
    saved = rounds.read_entries()
    assert saved[0].round == 23
    assert rounds.confirmed_result('epl', 'Bournemouth', 'Brighton', kickoff, saved)
