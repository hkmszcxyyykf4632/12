from copy import deepcopy
from datetime import timedelta
import pytest

from football import football_forecasts as ff, odds_signals as signals
from football.odds_forecast import build
from football.odds_reference import preferred
from test_football_forecasts import AT, sandbox


@pytest.fixture(autouse=True)
def secondary_provider(sandbox):
    for q in sandbox['quotes']:
        q['provider'] = 'DraftKings'


def macau_quotes(row, unchanged=False):
    return [{**deepcopy(q), 'provider': '澳门彩票有限公司', 'source': 'https://www.macau-slot.com/content/soccer/',
             'via': 'macau-slot', 'line': -.5 if unchanged else q['line'],
             'fetchedAt': (AT-timedelta(minutes=1)).isoformat()} for q in row['quotes']]


def test_macau_has_priority_even_when_secondary_quote_is_newer(sandbox):
    sandbox['quotes'] += macau_quotes(sandbox)
    result = signals.analyse(sandbox, AT)
    assert preferred(result['primary']['after'])
    assert result['referencePolicy']['usingPreferred']
    assert preferred(ff.quote_for(sandbox, AT))
    assert all(preferred(c['after']) for c in result['changes'])


def test_unchanged_macau_does_not_borrow_secondary_movement(sandbox):
    sandbox['quotes'] += macau_quotes(sandbox, unchanged=True)
    result = signals.analyse(sandbox, AT)
    assert not result['eligible']
    assert result['referencePolicy']['usingPreferred']


def test_macau_latest_cannot_borrow_draftkings_opening(sandbox):
    current = macau_quotes(sandbox)[0]
    sandbox['quotes'].append(current)
    result = signals.analyse(sandbox, AT)
    assert not result['eligible']


def test_stale_macau_blocks_instead_of_using_secondary(sandbox, monkeypatch):
    old = macau_quotes(sandbox)
    for q in old:
        q['fetchedAt'] = (AT-timedelta(minutes=16)).isoformat()
    sandbox['quotes'] += old
    result = signals.analyse(sandbox, AT)
    assert not result['referencePolicy']['usingPreferred']
    assert result['referencePolicy']['mode'] == 'unavailable'
    assert result['primary'] is None and not result['eligible']
    assert '均无可核实' in result['reason']
    assert ff.quote_for(sandbox, AT) is None
    monkeypatch.setattr(ff, 'build_prediction', lambda *a: pytest.fail('must not predict from another company'))
    assert not ff.generate(sandbox, 'initial')
    assert ff.status(sandbox)['stages']['initial']['report'] is None


def test_only_secondary_market_is_not_a_forecast_source(sandbox):
    result = signals.analyse(sandbox, AT)
    assert not result['eligible'] and result['changes'] == []
    assert result['referencePolicy']['actualProviders'] == []
    assert ff.quote_for(sandbox, AT) is None


def test_non_asian_signal_requires_same_provider_and_feed(sandbox):
    sandbox['quotes'] += macau_quotes(sandbox)
    quote = sandbox['quotes'][-2]
    assert ff.quote_for(sandbox, AT, {**quote, 'provider': 'DraftKings'}) is None
    assert ff.quote_for(sandbox, AT, {**quote, 'via': 'other'}) is None
    assert ff.quote_for(sandbox, AT, quote) == quote


def test_provider_matching_does_not_relabel_averages():
    assert preferred({'provider': 'Macau-Slot'})
    assert preferred({'provider': '澳門彩票有限公司'})
    assert not preferred({'provider': '澳门市场平均'})
    assert not preferred({'provider': 'DraftKings'})


def test_only_macau_totals_does_not_get_displayed_as_a_macau_handicap():
    from football.odds_reference import policy
    quotes, receipt = policy([{'provider':'澳门彩票有限公司','market':'total-goals','line':2.5}])
    assert quotes == [] and not receipt['usingPreferred']
