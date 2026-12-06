"""Market commentary calculated from identified quotes and dated observations."""
from datetime import date, datetime, timezone
from math import isfinite
from statistics import mean


def numeric(value):
    return type(value) in (int, float) and isfinite(value)


def price(value):
    return f'{value:,.2f}'


def stock_view(context):
    bars, stock = context['prices'], context['stock']
    closes = [b['adjustedClose'] for b in bars]
    close = closes[-1]
    ma5, ma10, ma20 = (mean(closes[-n:]) for n in (5, 10, 20))
    count = min(60, len(closes))
    medium_avg = mean(closes[-count:])
    short_move = close / closes[-6] - 1
    medium_move = close / closes[-count] - 1
    week = 'up' if short_move > .01 and close > ma5 > ma10 else 'down' if short_move < -.01 and close < ma5 < ma10 else 'flat'
    quarter = 'up' if medium_move > .05 and close > ma20 > medium_avg else 'down' if medium_move < -.05 and close < ma20 < medium_avg else 'flat'
    label = {'up': '偏升', 'down': '偏跌', 'flat': '横盘'}
    short = (f"{stock.get('name') or stock['code']}截至{bars[-1]['date']}的复权收盘为{price(close)}。"
             f"近5个交易日变动{short_move:+.2%}，5日均线{price(ma5)}，10日均线{price(ma10)}，短期判断{label[week]}。")
    longer = (f"观察最近{count}个收盘，首尾变动{medium_move:+.2%}。20日均线{price(ma20)}，"
              f"{count}日均线{price(medium_avg)}，季度判断{label[quarter]}。")
    details = [{'title': '怎样得出方向', 'text': '短期要求5日涨跌超过1%，且收盘、5日、10日均线同向排列。中期要求观察区间涨跌超过5%，且收盘、20日、区间均线同向排列。条件不一致时判横盘。'},
               {'title': '判断何时可能失准', 'text': f'近20个交易日复权收盘范围为{price(min(closes[-20:]))}至{price(max(closes[-20:]))}。跳空、业绩公告或趋势反转均可能令历史走势失去参考价值。命中率由已到期的实际预测计算。'}]
    volumes = [r.get('volume') for r in bars[-21:]]
    if len(volumes) == 21 and all(numeric(v) and v >= 0 for v in volumes) and mean(volumes[:-1]) > 0:
        details.append({'title': '成交是否配合', 'text': f'最近完成交易日成交量为此前20个交易日日均的{volumes[-1] / mean(volumes[:-1]):.2f}倍。'})
    return {'week': week, 'quarter': quarter, 'summary': [short, longer], 'details': details}


def asset_view(ident, asset, as_of):
    name = asset.get('name') or ident
    current, change = asset.get('price'), asset.get('changePercent')
    if not numeric(current) or current <= 0 or asset.get('currency') != 'USD':
        return {'asset': ident, 'report': None, 'message': f'{name}尚无可核实的美元报价。'}
    quote_time = asset.get('quotedAt') or asset.get('fetchedAt') or asset.get('updatedAt')
    try:
        observed = datetime.fromisoformat(str(quote_time).replace('Z', '+00:00'))
        age = (as_of - observed).total_seconds()
    except (ValueError, TypeError):
        return {'asset': ident, 'report': None, 'message': '报价缺少有效时间，正在等待下一次采集。'}
    if age < -300:
        return {'asset': ident, 'report': None, 'message': '报价时间异常，正在等待下一次采集。'}
    unit = asset.get('unit') or '美元'
    basis = asset.get('changeBasis') or '较上一交易日'
    change_text = f'{basis}{change:+.2f}%' if numeric(change) else '来源未给出同口径涨跌幅'
    summary = [f"{name}最近一次报价为{price(current)} {unit}，{change_text}。"]
    indicators = asset.get('technicals') or {}
    history = asset.get('history') or asset
    closed = {}
    cutoff = as_of.astimezone(timezone.utc).date()
    for b in history.get('bars') or []:
        try:
            day = date.fromisoformat(b['date'])
        except (TypeError, KeyError, ValueError):
            continue
        if day < cutoff and numeric(b.get('close')) and b['close'] > 0:
            closed[day] = b['close']
    ordered = sorted(closed)
    details = []
    if all(numeric(indicators.get(k)) and indicators[k] > 0 for k in ('ma5', 'ma10', 'ma20')):
        m5, m10, m20 = (indicators[k] for k in ('ma5', 'ma10', 'ma20'))
        level = current
        timing = '同一连续合约的最近报价及日线指标'
    elif (len(ordered) >= 20 and (cutoff - ordered[-1]).days <= (2 if ident == 'bitcoin' else 6)
            and history.get('symbol') == asset.get('symbol') and history.get('symbol')):
        recent = [closed[d] for d in ordered[-20:]]
        m5, m10, m20 = (mean(recent[-n:]) for n in (5, 10, 20))
        level = recent[-1]
        timing = f"{history.get('provider') or '日线来源'}截至{ordered[-1]}的日收盘"
    else:
        timing = None
    if timing:
        trend = '短线均线向上排列' if level > m5 > m10 > m20 else '短线均线向下排列' if level < m5 < m10 < m20 else '均线方向不一致'
        summary.append(f'按{timing}计算，5日、10日、20日均线为{price(m5)}、{price(m10)}、{price(m20)}，{trend}。')
        details.append({'title': '接下来核对什么', 'text': f'20日均线在{price(m20)}。后续收盘能否持续站在这条线的同一侧，是核对当前走势的一个条件。'})
    elif numeric(change):
        direction = '高于' if change > 0 else '低于' if change < 0 else '持平于'
        summary.append(f'此报价{direction}比较期起点。近期可核对的日线不足20根，单次涨跌尚不足以判断中期方向。')
    else:
        summary.append('现有报价只能定位价格水平，还缺少同口径的变化记录。')
    details.append({'title': '数据口径', 'text': ('比特币全天交易，24小时涨跌与UTC自然日收盘分别计算。' if ident == 'bitcoin'
        else '采用美元连续期货报价。换月会改变连续合约的比较口径。') + ('目前展示上次记录，采集已超过两小时。' if age > 7200 else '')})
    return {'asset': ident, 'report': {'engine': 'fengyi-market-v1', 'summary': summary, 'details': details,
        'generatedAt': asset.get('fetchedAt') or asset.get('updatedAt') or quote_time,
        'quoteTime': quote_time, 'quoteTimeKind': '报价' if asset.get('quotedAt') else '采集',
        'stale': age > 7200, 'source': asset.get('source'), 'provider': asset.get('provider')}}
