from copy import deepcopy

from football import evidence_reviews as er
from football.review_digest import digest
from test_local_evidence_review import football


def test_score_only_review_never_claims_completed_process_analysis(tmp_path, monkeypatch):
    monkeypatch.setattr(er, 'STATE', tmp_path)
    dossier = football()
    dossier['matchContext'] = {'events': [], 'goalsReconciled': False}
    dossier['facts'] = [f for f in dossier['facts'] if f['category'] in ('result', 'market')]
    before = deepcopy(dossier)
    report = er.build_review('football', 'fixture', dossier, True)
    assert report['analysisStatus'] == 'limited'
    assert report['reading']['processAvailable'] is False
    assert report['reading']['causesVerified'] is False
    assert dossier == before


def test_summary_keeps_every_verified_goal_and_single_score_wording():
    dossier = football()
    dossier['original']['scoreCandidates'] = [[0, 1]]
    result = digest(dossier)
    prose = str(result['sections'])
    assert "10'" in prose and "30'" in prose and "90'+2'" in prose
    assert '两个参考比分' not in prose
    assert '保存的参考比分已全部落空' in prose
    assert result['causesVerified'] is False


def test_unreconciled_event_cannot_explain_a_loss():
    dossier = football()
    dossier['matchContext']['goalsReconciled'] = False
    dossier['matchContext']['events'] = [e for e in dossier['matchContext']['events'] if e['type'] == 'goal']
    result = digest(dossier)
    assert result['processAvailable'] is False
    assert "10'" not in str(result['sections'])


def test_racing_withdrawal_keeps_return_separate_from_loss():
    d = {'domain': 'racing', 'original': {'pick': 'one'}, 'facts': [],
         'raceContext': {'entries': [{'id': 'one', 'name': '测试马', 'number': 1, 'withdrawn': True}]}}
    prose = str(digest(d)['sections'])
    assert '退出，不计独赢失败' in prose
    assert '独赢未命中' not in prose


def test_running_evidence_is_specific_to_selected_horse_and_leaves_raw_records_in_dossier():
    d = {'domain': 'racing', 'original': {'pick': 'one'},
         'raceContext': {'entries': [{'id': 'one', 'name': '测试马', 'number': 1,
                                       'place': 3, 'running': '7 8 6 3'}]},
         'facts': [{'category': 'running', 'text': f'测试马第{i}段位置'} for i in range(1, 5)] +
                  [{'category': 'running', 'text': '另一匹马出闸受阻'}]}
    result = digest(d)
    assert result['processAvailable'] is True
    assert '追前3位' in str(result['sections'])
    assert '第4段位置' not in str(result['sections']) and len(d['facts']) == 5
    assert '另一匹马' not in str(result['sections'])
    assert result['causesVerified'] is False


def test_card_only_process_is_displayed_without_claiming_a_verified_goal():
    d = football()
    d['matchContext']['goalsReconciled'] = False
    d['matchContext']['events'] = [e for e in d['matchContext']['events'] if e['type'] == 'red-card']
    result = digest(d)
    assert result['processAvailable'] is True
    assert '红牌' in result['sections'][1]['text']
    assert '目前只有赛果' not in result['sections'][1]['text']
