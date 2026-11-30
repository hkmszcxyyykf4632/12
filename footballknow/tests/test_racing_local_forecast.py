from copy import deepcopy

import pytest

from football.racing_local_forecast import MODEL, _history, build_report
from datetime import date


def record(day='2026-11-01', place=2, **extra):
    return {'date': day, 'place': place, 'position': str(place), 'course': '沙田',
            'surface': '草地', 'distance': 1200, **extra}


def context(total=6):
    entries = [{'id': f'H{i}', 'number': str(i), 'name': f'测试马{i}'} for i in range(total)]
    return {'phase': 'pre', 'asOf': '2026-11-29T12:00:00+08:00',
            'race': {'date': '2026-11-30', 'status': 'scheduled', 'course': 'ST',
                     'distance': '1,200', 'track': '草地 A 跑道', 'entries': entries},
            'horses': [{'id': e['id'], 'profile': {'name': e['name']},
                        'records': [record(f'2026-11-{d:02}', i + 2) for d in range(1, 7)]}
                       for i, e in enumerate(entries)]}


def test_selects_consistent_runner_over_one_win_and_is_deterministic():
    value = context()
    value['horses'][1]['records'] = [record(place=1)]
    report = build_report(value)
    assert report['pick'] == 'H0'
    shuffled = deepcopy(value)
    shuffled['horses'].reverse()
    shuffled['race']['entries'].reverse()
    for horse in shuffled['horses']:
        horse['records'].reverse()
    assert build_report(shuffled) == report
    assert MODEL == 'local-racing-1'


def test_dates_duplicates_and_invalid_finishes_cannot_inflate_history():
    valid = record()
    rows = [valid, {**valid, 'raceId': '2026-11-01-ST-2'},
            record('2026-11-30', 1), record('2026-12-01', 1),
            record('bad', 1), record('2026-02-30', 1),
            record('2026-11-02', 1, withdrawn=True),
            record('2026-11-03', 1, position='DNF'),
            record('2026-11-04', 0), record('2026-11-05', True),
            record('2026-11-06', 1.5), record('2026-11-07', None),
            record('2026-11-08', 1, raceId='2026-12-01-ST-1')]
    assert len(_history(rows, date(2026, 11, 30))) == 1
    assert _history([record(), record(place=3)], date(2026, 11, 30)) == []


def test_normalized_conditions_and_unknowns():
    value = context()
    for row in value['horses'][0]['records']:
        row.update(course='Sha Tin', surface='TURF', distance='1,200')
    report = build_report(value)
    assert '同场同跑道同途程6场' in report['details'][0]['text']
    value['race']['track'] = ''
    report = build_report(value)
    assert '有效样本未知，未按零表现扣分' in report['details'][0]['text']
    assert '胜率' in report['details'][0]['text']


def test_profiles_are_not_evidence_and_coverage_rounds_up():
    value = context(7)
    for horse in value['horses'][3:]:
        horse['records'] = []
    with pytest.raises(ValueError, match='至少需要 4 匹'):
        build_report(value)
    value = context(3)
    value['horses'][2]['records'] = []
    with pytest.raises(ValueError, match='至少需要 3 匹'):
        build_report(value)


def test_unknown_runners_and_withdrawn_do_not_enter_shortlist():
    value = context()
    value['race']['entries'][0]['withdrawn'] = True
    value['horses'][1]['records'] = []
    report = build_report(value)
    assert not {'H0', 'H1'} & set(report['shortlist'])
    assert '4匹有可核对' in report['summary'][1]


def test_schema_and_market_quotes_never_use_result_odds():
    value = context()
    for horse in value['horses']:
        for row in horse['records']:
            row['winOdds'] = 999999
    value['marketSnapshot'] = {'pools': [{'type': 'WIN', 'retained': True,
                                        'quotes': [{'value': '1.0'}]}]}
    report = build_report(value)
    assert 2 <= len(report['summary']) <= 3
    assert all(0 < len(p) <= 220 for p in report['summary'])
    assert 1 <= len(report['details']) <= 5
    assert all(0 < len(d['title']) <= 40 and 0 < len(d['text']) <= 800 for d in report['details'])
    assert report['pick'] in report['shortlist']
    assert len(report['shortlist']) == len(set(report['shortlist'])) <= 3
    assert '999999' not in str(report)
    assert '已保存本场赛前独赢报价' in str(report)
    assert '没有合格赛前独赢报价' not in str(report)


def test_asof_and_phase_are_respected():
    value = context()
    value['asOf'] = '2026-10-30T12:00:00+08:00'
    with pytest.raises(ValueError, match='赛前有效赛绩不足'):
        build_report(value)
    value = context()
    value['phase'] = 'post'
    with pytest.raises(ValueError, match='只用于'):
        build_report(value)
