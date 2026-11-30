"""Deterministic, cache-only pre-race evidence ordering; not win probabilities."""
import math
import re
from datetime import date

MODEL = 'local-racing-1'


def _day(value):
    try:
        return date.fromisoformat(str(value))
    except ValueError:
        return None


def _number(value):
    try:
        number = float(str(value).replace(',', '').strip())
        return number if not isinstance(value, bool) and math.isfinite(number) and number > 0 else None
    except (TypeError, ValueError):
        return None


def _course(value):
    value = str(value or '').upper().replace(' ', '')
    if value in {'ST', 'SHATIN'} or '沙田' in value:
        return 'ST'
    if value in {'HV', 'HAPPYVALLEY'} or '跑馬地' in value or '跑马地' in value:
        return 'HV'
    return None


def _surface(value):
    value = str(value or '').upper()
    if any(token in value for token in ('全天候', 'ALL WEATHER', 'ALL-WEATHER', 'AWT')):
        return 'AWT'
    if '草地' in value or 'TURF' in value:
        return 'TURF'
    return None


def _history(records, cutoff):
    by_day = {}
    for row in records or []:
        observed = _day(row.get('date'))
        place = _number(row.get('place'))
        position = str(row.get('position') or '').strip()
        if (not observed or observed >= cutoff or row.get('withdrawn') or not place
                or not place.is_integer() or re.search(r'退出|取消|WV|WX|DNF|DISQ|未完成|未完赛', position, re.I)):
            continue
        if position and not re.fullmatch(r'\d+(?:\s*(?:DH|平頭|平头))?', position, re.I):
            continue
        if position and int(re.match(r'\d+', position)[0]) != place:
            continue
        ident = str(row.get('raceId') or '')
        if ident and ident[:10] != observed.isoformat():
            continue
        item = {'date': observed, 'place': int(place),
                'course': _course(row.get('course') or row.get('track')),
                'surface': _surface(row.get('surface') or row.get('track')),
                'distance': _number(row.get('distance'))}
        by_day.setdefault(observed, []).append(item)
    result = []
    for observed, rows in by_day.items():
        # A horse cannot start twice in one day; conflicting copies are unusable.
        if len({r['place'] for r in rows}) != 1:
            continue
        item = {'date': observed, 'place': rows[0]['place']}
        for key in ('course', 'surface', 'distance'):
            values = {r[key] for r in rows if r[key] is not None}
            item[key] = next(iter(values)) if len(values) == 1 else None
        result.append(item)
    return sorted(result, key=lambda r: r['date'], reverse=True)


def _score(rows):
    # Reciprocal placing has no invented field size. Five neutral pseudo-starts
    # shrink small samples toward a fixed rule baseline, not a learned win rate.
    weights = list(range(len(rows), 0, -1))
    mean = sum(w / r['place'] for w, r in zip(weights, rows)) / sum(weights)
    return (len(rows) * mean + 5 * 0.25) / (len(rows) + 5)


def build_report(context):
    race = context['race']
    cutoff = _day(race.get('date'))
    if context.get('phase', 'pre') != 'pre' or race.get('status') != 'scheduled' or not cutoff:
        raise ValueError('本地模型只用于日期明确的待开赛赛事。')
    if context.get('asOf'):
        observed = _day(str(context['asOf'])[:10])
        if not observed:
            raise ValueError('资料时间不明确，暂不生成本地预测。')
        cutoff = min(cutoff, observed)
    active = {e['id']: e for e in race.get('entries', []) if not e.get('withdrawn')}
    horses = {h['id']: h for h in context.get('horses', [])}
    course = _course(race.get('course') or race.get('courseName'))
    surface = _surface(race.get('surface') or race.get('track'))
    distance = _number(race.get('distance'))
    supported = []
    for ident, entry in active.items():
        history = _history(horses.get(ident, {}).get('records'), cutoff)
        if not history:
            continue
        recent = history[:10]
        same = [r for r in history if course and surface and distance
                and (r['course'], r['surface'], r['distance']) == (course, surface, distance)][:10]
        score = _score(recent)
        if same:
            score = 0.7 * score + 0.3 * _score(same)
        supported.append({'id': ident, 'entry': entry, 'recent': recent, 'same': same, 'score': score})
    required = max(math.ceil(len(active) / 2), min(3, len(active)))
    if not active or len(supported) < required:
        raise ValueError(f'赛前有效赛绩不足：{len(supported)}/{len(active)} 匹有可核对实际名次，至少需要 {required} 匹；暂不推荐。')
    supported.sort(key=lambda h: (-h['score'], -len(h['recent']), h['id']))
    chosen = supported[:3]

    def label(horse):
        entry = horse['entry']
        return f"{str(entry.get('number') or '')[:8]}号{str(entry.get('name') or horse['id'])[:30]}"

    first = chosen[0]
    recent, same = first['recent'], first['same']
    detail_rows = []
    for horse in chosen:
        rows, matched = horse['recent'], horse['same']
        placings = '、'.join(str(r['place']) for r in rows)
        same_text = (f"同场同跑道同途程{len(matched)}场，冠军{sum(r['place'] == 1 for r in matched)}场、前三{sum(r['place'] <= 3 for r in matched)}场"
                     if matched else '同场同跑道同途程有效样本未知，未按零表现扣分')
        detail_rows.append({'title': label(horse), 'text':
            f"最近{len(rows)}场有效赛绩（{rows[-1]['date']}至{rows[0]['date']}），由近至远名次：{placings}。{same_text}。"
            + ('细分样本不超过5场，不能据此确定适应性。' if len(matched) <= 5 else '细分成绩仍受班次及对手差异影响。')
            + f"规则排序分{horse['score']:.3f}，不是胜率；负磅、档位、评分及对手强弱未作校准，不能据此推断伤患或练马师意图。"})
    market = context.get('marketSnapshot') or {}
    win = next((p for p in market.get('pools', []) if p.get('type') == 'WIN' and p.get('quotes')), None)
    market_text = '本场没有合格赛前独赢报价，未补造赔率。'
    if win:
        market_text = '已保存本场赛前独赢报价；报价未参与排序，单次报价不能推断资金流或走势。'
    detail_rows.append({'title': '方法与资料边界', 'text':
        '只采纳资料时点及本场日期之前、有明确正整数名次的实际赛绩；同日重复合并、名次冲突排除，退出及未完成不计。'
        '近10场以内按新近至较早赋权n至1，对名次倒数取加权均值；用实际场数与5个固定0.25基准样本收缩，降低小样本影响。'
        '有同场同跑道同途程记录时，近期项占70%、同条件项占30%，两项各自收缩；缺少同条件记录仅用近期项。'
        '排序分只是规则证据顺序，未经训练或胜率校准，不能视为实际获胜概率。未知资料不当作零表现，未用晨操或步速推演增加分数。'
        + market_text})
    return {'summary': [
        f"本地赛前首选{label(first)}；关注{'、'.join(label(h) for h in chosen)}。首选最近{len(recent)}场有效赛绩，前三{sum(r['place'] <= 3 for r in recent)}场；同场同跑道同途程{len(same)}场有效记录。",
        f"本场{len(active)}匹出赛马中，{len(supported)}匹有可核对赛前赛绩；其余资料未知。排序来自近期名次及同条件记录，并收缩小样本影响，不是胜率。细分样本少、班次及对手差异可能改变判断；临场退出或条件变化须重核。"],
        'pick': first['id'], 'shortlist': [h['id'] for h in chosen], 'details': detail_rows}
