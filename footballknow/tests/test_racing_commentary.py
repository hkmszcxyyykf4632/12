from football.racing_commentary import race_reading, runner_comment
from football.review_briefs import archived_comments


def horse(ident, name, path, place, **other):
    return dict(id=ident, name=name, running=path, place=place, evidenceIds=[ident], **other)


def test_ranking_miss_and_individual_finishing_efforts():
    a = horse('p', '首选马', '7 7 2', 2, margin='頸位')
    b = horse('b', '关注马甲', '6 6 1', 1)
    c = horse('c', '关注马乙', '10 12 4', 4)
    extra = horse('x', '无关马', '1 1 9', 9)
    dossier = {'raceContext': {'entries': [extra, b, c, a]},
               'original': {'pick': 'p', 'shortlist': ['p', 'b', 'c']}}
    result = race_reading(dossier)
    assert result['processAvailable']
    notes = result['sections']
    assert notes[0]['title'] == '选马得失' and '独赢错在把首选马排在它前面' in notes[0]['text']
    assert [n['horseId'] for n in notes[1:]] == ['p', 'b', 'c']
    assert '追前5位' in notes[1]['text'] and '颈位' in notes[1]['text']
    assert '夺冠' in notes[2]['text'] and '追前8位' in notes[3]['text']


def test_fades_withdrawals_conflicting_points_and_dead_heat():
    assert '末段被3匹赶过' in runner_comment(horse('a', '甲', '1 1 4', 4))[0]
    assert '退出' in runner_comment(horse('a', '甲', '1 1 4', None, withdrawn=True))[0]
    assert runner_comment(horse('a', '甲', '1 4 7', 3))[1] is False
    a, b = horse('a', '甲', '2 1', 1), horse('b', '乙', '1 1', 1)
    notes=race_reading({'raceContext': {'entries':[a,b]}, 'original': {'pick':'a', 'shortlist':['b']}})['sections']
    assert [n.get('horseId') for n in notes] == ['a','b']
    assert '命中' in notes[0]['title']


def test_only_compare_recorded_splits_for_equal_distances():
    a=horse('a','甲','6 2',2,lastSplit={'metres':400, 'seconds':22.5})
    b=horse('b','乙','1 1',1,lastSplit={'metres':400, 'seconds':22.8})
    assert '比头马快0.30秒' in runner_comment(a,b)[0]
    b['lastSplit']['metres']=200
    assert '比头马快' not in runner_comment(a,b)[0]


def test_old_snapshot_never_assigns_another_horses_trip():
    row = horse('HK_2020_A001','小龙',None,2,number='1')
    snap={'raceContext':{'entries':[row]},'original':{'pick':row['id']},
          'facts':[{'category':'running','text':'2号 小龙王（A002）：沿途走位 1 1 2；最终名次 2。'},
                   {'category':'running','text':'1号 小龙（A001）：沿途走位 8 7 2；最终名次 2。'}]}
    assert '追前5位' in archived_comments(snap)[row['id']]
