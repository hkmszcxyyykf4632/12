"""Plain explanations derived from the sealed forecast, never from the result."""
import math
from .odds_reference import PREFERRED, preferred, backup_quote, same_reference


def handicap(value):
    if value == 0:
        return '平手'
    return ('让' if value < 0 else '受让') + f'{abs(value):g}球'


def loss_condition(name, own_line):
    # Net goals are integers; quarter lines settle as two half-stakes.
    whole = math.floor(abs(own_line))
    fraction = round(abs(own_line) - whole, 2)
    if own_line == 0:
        return f'{name}输球就输盘，打平退回本金。'
    if own_line < 0:
        if fraction == .5:
            return f'{name}至少赢{whole + 1}球才赢盘；' + (f'只赢{whole}球也输盘。' if whole else '打平或输球都输盘。')
        if fraction == .75:
            return f'{name}赢{whole + 1}球只赢半注，至少赢{whole + 2}球才全赢。'
        if fraction == .25:
            return (f'{name}只赢{whole}球仍输半注，' if whole else f'{name}打平输半注，') + f'至少赢{whole + 1}球才赢盘。'
        return f'{name}赢{whole}球退回本金，至少赢{whole + 1}球才赢盘；不足{whole}球就输盘。'
    if fraction == .5:
        return f'{name}输{whole + 1}球或以上就输盘。'
    if fraction == .75:
        return f'{name}输{whole + 1}球会输半注，输{whole + 2}球或以上全输。'
    if fraction == .25:
        return (f'{name}输{whole}球只赢半注，' if whole else f'{name}打平只赢半注，') + f'输{whole + 1}球或以上全输。'
    return f'{name}输{whole}球退回本金，输{whole + 1}球或以上就输盘。'


def explain(report, receipt):
    quote = report.get('quote') or {}
    signal = report.get('oddsSignal') or {}
    before, after = signal.get('before') or {}, signal.get('after') or {}
    side, line = receipt.get('asianSide'), receipt.get('line')
    if side not in ('H', 'A') or type(line) not in (int, float) or not math.isfinite(line):
        return None
    if receipt.get('provider') and quote.get('provider') and receipt['provider'] != quote['provider'] and not (preferred(receipt) and preferred(quote)):
        return None
    if quote.get('line') is not None and quote['line'] != line:
        return None
    names = {'H': receipt.get('home', '主队'), 'A': receipt.get('away', '客队')}
    pick = names[side]
    own_line = line * (1 if side == 'H' else -1)
    provider = quote.get('provider') or receipt.get('provider') or '来源未保存'
    selected = f'{pick}{handicap(own_line)}'
    market = '原记录未保存可核对的前后盘口。'
    source_matches = preferred(quote) and same_reference(quote, before, after)
    if before and after and before.get('provider') == after.get('provider') and before.get('market') == after.get('market') and before.get('via') == after.get('via'):
        label = {'opening': '来源开盘', 'first-observed': '本站首次记录',
                 'same-opponent-same-venue': '上次同对手、同主客场记录'}.get(signal.get('basis'), '前次记录')
        if after.get('market') == 'asian-handicap' and all(type(q.get('line')) in (int, float) for q in (before, after)):
            if before['line'] == after['line']:
                market = f"{provider}：{names['H']}{handicap(after['line'])}，让球数没变。"
            else:
                market = f"{provider}：{names['H']}从{label}的{handicap(before['line'])}，变成{handicap(after['line'])}。"
            a, b = before.get('prices', {}).get(side), after.get('prices', {}).get(side)
            if type(a) in (int, float) and type(b) in (int, float):
                market += f'{pick}赔率{a:.2f}→{b:.2f}。'
        else:
            market = f"原记录的变化来自{provider}的" + {'90-minute-1x2': '胜平负', 'total-goals': '大小球'}.get(after.get('market'), '其他市场') + '，不是亚洲让球数变化。'
    details = [p for p in report.get('details', []) if isinstance(p, dict)]
    form = next((p.get('text', '').replace('。。', '。') for p in details if p.get('title') == '阵容与往绩'), '')
    reason = f'原规则跟随报价变化选择{selected}。'
    if report.get('model') == 'fengyi-odds-change-v1':
        if after.get('market') not in ('asian-handicap', '90-minute-1x2') or signal.get('side') not in ('H', 'A'):
            reason = f'变盘触发了本场研究，但大小球或和局赔率本身不能决定选哪队；当时用往绩模型和这条亚洲盘计算后选择{selected}。'
        reason += '但原分析没有核实这次变盘的原因，不能仅凭变盘认定这一边更值得选。'
    else:
        reason = '原分析没有保存清楚的选边论证；下方保留原文。'
    risk = loss_condition(pick, own_line)
    if not report.get('lineupsConfirmed'):
        risk += '发布时未确认首发，关键球员是否出场还没有纳入判断。'
    scores = receipt.get('scoreCandidates') or [receipt.get('score')]
    scores = [s for s in scores if isinstance(s, (list, tuple)) and len(s) == 2 and all(type(x) is int for x in s)]
    score_text = '、'.join(':'.join(map(str, s)) for s in scores)
    score_method = '原规则只从所选亚洲盘不输盘的比分中挑选；这不能证明其他比分机会低。' if report.get('model') == 'fengyi-odds-change-v1' else '原记录的比分推导见下方原文。'
    score_text = ('参考' + score_text + '（主队在前）。' + score_method) if score_text else '原记录未保存有效比分。'
    return {'version': 'plain-sealed-evidence-v1', 'provider': provider, 'requiredProvider': PREFERRED,
            'matchesRequiredProvider': preferred({'provider': provider}), 'usesOfficialBackup': backup_quote(quote), 'comparablePreferredSignal': source_matches, 'issuedAt': report.get('issuedAt'),
            'origin': '原赛前记录的通俗说明，不补写当时未做的分析',
            'sections': [{'title': '盘口变了什么', 'text': market}, {'title': '为什么这样选', 'text': reason},
                         {'title': '哪里可能错', 'text': risk}, {'title': '比分怎么看', 'text': score_text}],
            'form': form, 'originalDetails': details}
