from copy import deepcopy
from datetime import datetime, timezone, timedelta
import pytest
from football import hkjc_football_odds as h, macau_odds as m
from football.odds_reference import policy, same_reference, PREFERRED

NOW = datetime(2026, 12, 6, 3, tzinfo=timezone.utc)


def match():
    line = {'main': True, 'status': 'AVAILABLE', 'lineId': 'L1', 'condition': '0/-0.5',
            'combinations': [{'str': side, 'status': 'AVAILABLE', 'selections': [{'str': side}], 'currentOdds': price}
                             for side, price in [('H', '1.92'), ('A', '1.88')]]}
    return {'id': '42', 'status': 'PREEVENT', 'kickOffTime': (NOW + timedelta(hours=3)).isoformat(),
            'tournament': {'code': 'ISA'}, 'homeTeam': {'name_en': 'Genoa'}, 'awayTeam': {'name_en': 'AC Torino'},
            'foPools': [{'id': '17', 'oddsType': 'HDC', 'inplay': False, 'status': 'SELLINGSTARTED', 'lines': [line]}]}


def test_two_companies_are_never_combined_into_one_move():
    row = match()
    hk = h.parse(row, NOW)
    q = hk['quotes'][0]
    assert (hk['league'], hk['teams'], q['line'], q['prices']) == ('seriea', {'home':'Genoa','away':'Torino'}, -.25, {'H':1.92,'A':1.88})
    primary = {**q, 'provider': PREFERRED, 'via': m.VIA, 'source': m.OFFICIAL}
    assert policy([q,primary])[0] == [primary]
    assert policy([q])[1]['mode'] == 'hkjc-fallback'
    assert not same_reference(q,primary,q)
    assert same_reference(q,q,q)
    assert policy([{**q, 'source':'https://example.org'}])[0] == []
    assert policy([{**q, 'market':'three-way-handicap'}])[0] == []
    snap = {'updatedAt': NOW.isoformat(), 'events':[hk]}
    fixture = {k:hk[k] for k in ['league','teams','kickoff']}
    assert m.overlay_rows([fixture], {}, NOW, fallback_snapshot=snap)[0]['quotes'] == [q]
    stale = m.overlay_rows([fixture], {}, NOW+timedelta(minutes=16), fallback_snapshot=snap)[0]
    assert not stale['quotes'] and 'marketFixtureVerifiedAt' not in stale


@pytest.mark.parametrize('change', ['inplay','half','not-main','stopped','duplicate','missing-price','already-started','wrong-side'])
def test_rejects_other_or_unavailable_markets(change):
    row = match()
    pool = row['foPools'][0]
    line = pool['lines'][0]
    if change == 'inplay': pool['inplay'] = True
    if change == 'half': pool['oddsType'] = 'FHA'
    if change == 'not-main': line['main'] = False
    if change == 'stopped': line['status'] = 'SUSPENDED'
    if change == 'duplicate': pool['lines'].append(deepcopy(line))
    if change == 'missing-price': line['combinations'][1]['currentOdds'] = 'nan'
    if change == 'already-started': row['kickOffTime'] = NOW.isoformat()
    if change == 'wrong-side': line['combinations'][0]['selections'][0]['str'] = 'A'
    assert h.parse(row, NOW) is None
