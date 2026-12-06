"""Evidence-bound reading view without a fixed sentence count."""
from .local_evidence_review import football_outcome, display, score


def digest(dossier):
    domain = dossier.get('domain')
    if domain not in ('football', 'racing'):
        return None
    facts = dossier.get('facts', [])
    original = dossier.get('original') or {}
    sections = []
    process = False
    if domain == 'football':
        outcome = football_outcome(dossier)
        context = dossier.get('matchContext') or {}
        events = context.get('events', [])
        goals = [e for e in events if e.get('type') in ('goal', 'penalty---scored', 'own-goal')]
        verified_goals = goals if context.get('goalsReconciled') else []
        stats = [f for f in facts if f.get('category') == 'statistics']
        incidents = [f for f in facts if f.get('category') in ('injury', 'substitution', 'discipline') and f.get('beforeEvent') is False]
        verified_events = [e for e in events if e in verified_goals or e.get('type') in ('substitution', 'red-card', 'yellow-red-card')]
        process = bool(verified_events or stats or incidents)
        if outcome:
            text = f"完场{display(outcome['actual'])}。"
            if outcome['targets']:
                text += '原比分选择' + '、'.join(map(display, outcome['targets'])) + ('，命中。' if outcome['exact'] else '，未命中。')
            if outcome['asian']:
                text += '原亚洲盘' + outcome['asian'] + '。'
            sections.append({'title': '原判断与结果', 'text': text})
        else:
            sections.append({'title': '原判断与结果', 'text': '90分钟赛果或原预测尚未核实，不能判定命中。'})
        if verified_events:
            text = '；'.join(f"{e.get('clock', '')} {e.get('text', '')}" for e in verified_events)
            sections.append({'title': '场上发生了什么', 'text': text + '。'})
        elif incidents:
            sections.append({'title': '场上发生了什么', 'text': '；'.join(f['text'] for f in incidents) + '。这些事件已记录，其对比赛的影响仍需结合前后过程核对。'})
        elif stats:
            sections.append({'title': '场上发生了什么', 'text': '；'.join(f['text'] for f in stats) + '。这些是全场统计；进球、红牌和换人经过还没有完整核实。'})
        else:
            sections.append({'title': '场上发生了什么', 'text': '目前只有赛果或报价，缺少已核实的比赛经过，尚不能解释胜负原因。'})
        mismatch = '命中结果不能单独证明赛前理由成立。'
        if outcome and outcome['targets'] and not outcome['exact']:
            expected, actual = outcome['targets'][0], outcome['actual']
            expected_margin, actual_margin = expected[0] - expected[1], actual[0] - actual[1]
            direction = lambda n: (n > 0) - (n < 0)
            if direction(expected_margin) != direction(actual_margin):
                mismatch = '主比分连胜、平、负方向都没有判断对。'
            else:
                mismatch = '主比分的胜、平、负方向相同，但赢球幅度或总进球数估计不对。'
            crossed = next((e for e in verified_goals if score(e.get('after')) and all(any(e['after'][i] > target[i] for i in (0, 1)) for target in outcome['targets'])), None)
            if crossed:
                mismatch += f"到{crossed.get('clock', '')}比分{display(crossed['after'])}时，保存的参考比分已全部落空。"
            mismatch += '这说明错在什么结果，具体成因仍要结合比赛过程查证。'
        sections.append({'title': '哪里与原判断不符', 'text': mismatch})
        subs = [e for e in events if e.get('type') == 'substitution']
        next_step = ('已记录换人；还需核对换下和换上球员的职责、换人时比分，以及之后机会出在哪一侧，才能判断调整影响。' if subs else
                     '先补齐首发、进球和换人记录，再检查原来预计的进攻与防守是否实现；不能直接把失利归因于阵容或意外。')
        sections.append({'title': '下次要补查什么', 'text': next_step})
    else:
        entries = (dossier.get('raceContext') or {}).get('entries', [])
        pick = next((e for e in entries if e.get('id') == original.get('pick')), None)
        name = pick.get('name', '原首选马') if pick else '原首选马'
        text = '原首选或正式名次尚未核实，不能判定独赢命中。'
        if pick and pick.get('withdrawn'):
            text = f'{name}退出，不计独赢失败。'
        elif pick and type(pick.get('place')) is int:
            text = f"原首选{pick.get('number', '')}号{name}，跑第{pick['place']}名；独赢{'命中' if pick['place'] == 1 else '未命中'}。位置、连赢、位置连赢另按每注结算。"
        sections.append({'title': '原判断与结果', 'text': text})
        running = [f for f in facts if f.get('category') in ('running', 'sectionals') and pick and name in f.get('text', '')]
        process = bool(running)
        sections.append({'title': '实际怎样跑', 'text': '；'.join(f['text'] for f in running) if running else f'尚缺{name}可核对的沿途位置或分段时间，不能只凭名次断定状态差。'})
        sections.append({'title': '比赛过程能说明什么', 'text': '走位和分段能定位领先、落后或追近的阶段；受阻、走外叠、步速和途程如何影响表现，还要对应竞赛报告或回放核实。' if running else '目前还没有查清，不能只凭最终名次解释整场表现。'})
        sections.append({'title': '下次要补查什么', 'text': f'对照{name}赛前预计跑法、出闸、沿途位置和末段，再查竞赛报告；区分意外受阻与全程顺利仍力弱，后续再验证。'})
    return {'version': 'plain-review-v1', 'processAvailable': process, 'causesVerified': False, 'sections': sections}
