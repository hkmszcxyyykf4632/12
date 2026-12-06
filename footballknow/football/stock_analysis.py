"""Immutable stock forecasts and outcomes measured after issuance, never backfilled."""
import hashlib
import json
import math
import sqlite3
import threading
from contextlib import contextmanager
from datetime import date, datetime, time, timedelta, timezone
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from .market_commentary import stock_view
from .files import STATE
from .finance import FOLDER, HK, load, now, refresh_history, stock
from .professional_prompts import VERSION as PROTOCOL_VERSION

LOCK = threading.Lock()
VERSION = 'hsi-forward-close-v1'
HORIZONS = {'week': (5, 0.01), 'quarter': (63, 0.05)}
MODEL = 'fengyi-stock-trend-v1'


class Detail(BaseModel):
    model_config = ConfigDict(extra='forbid')
    title: str = Field(min_length=1, max_length=40)
    text: str = Field(min_length=1, max_length=900)


class ForecastContent(BaseModel):
    model_config = ConfigDict(extra='forbid')
    summary: list[str] = Field(min_length=2, max_length=3)
    week: Literal['up', 'flat', 'down']
    quarter: Literal['up', 'flat', 'down']
    details: list[Detail] = Field(min_length=1, max_length=5)


@contextmanager
def connect():
    STATE.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(STATE / 'stock-forecasts.sqlite3', timeout=15)
    connection.row_factory = sqlite3.Row
    connection.execute('''CREATE TABLE IF NOT EXISTS forecasts (
        id INTEGER PRIMARY KEY, code TEXT NOT NULL, day TEXT NOT NULL, version TEXT NOT NULL,
        issued_at TEXT NOT NULL, model TEXT NOT NULL, snapshot_hash TEXT NOT NULL,
        content TEXT NOT NULL, UNIQUE(code, day, version))''')
    connection.execute('''CREATE TABLE IF NOT EXISTS outcomes (
        forecast_id INTEGER NOT NULL, horizon TEXT NOT NULL, base_date TEXT NOT NULL,
        target_date TEXT NOT NULL, return_value REAL NOT NULL, actual TEXT NOT NULL,
        correct INTEGER NOT NULL, evaluated_at TEXT NOT NULL,
        PRIMARY KEY(forecast_id, horizon), FOREIGN KEY(forecast_id) REFERENCES forecasts(id))''')
    try:
        with connection:
            yield connection
    finally:
        connection.close()


def completed_bars(history, at):
    """Exclude the entire current HK date; a partial daily candle is never scored."""
    today = at.astimezone(HK).date()
    days = {}
    for bar in history.get('bars') or []:
        try:
            day = date.fromisoformat(bar['date'])
        except (KeyError, TypeError, ValueError):
            continue
        value = bar.get('adjustedClose')
        if day < today and type(value) in (int, float) and math.isfinite(value) and value > 0:
            days[day] = bar
    return [days[day] for day in sorted(days)]


def outcome(forecast, horizon, history, at):
    sessions, threshold = HORIZONS[horizon]
    issued = datetime.fromisoformat(forecast['issued_at'])
    bars = sorted(completed_bars(history, at), key=lambda b: b['date'])
    eligible = [b for b in bars if b['date'] > issued.astimezone(HK).date().isoformat()]
    if len(eligible) <= sessions:
        return None
    base, target = eligible[0], eligible[sessions]
    change = target['adjustedClose'] / base['adjustedClose'] - 1
    actual = 'up' if change > threshold else 'down' if change < -threshold else 'flat'
    content = json.loads(forecast['content'])
    return {'baseDate': base['date'], 'targetDate': target['date'], 'return': change,
            'actual': actual, 'correct': content[horizon] == actual}


def evaluation(connection, code=None):
    where, args = (' WHERE f.code=?', [code]) if code else ('', [])
    forecasts = connection.execute('SELECT COUNT(*) FROM forecasts f' + where, args).fetchone()[0]
    result = {}
    for horizon, (sessions, threshold) in HORIZONS.items():
        query = 'SELECT o.correct,o.actual FROM outcomes o JOIN forecasts f ON f.id=o.forecast_id WHERE o.horizon=?'
        rows = connection.execute(query + (' AND f.code=?' if code else ''), [horizon] + args).fetchall()
        correct = sum(r['correct'] for r in rows)
        result[horizon] = {'published': forecasts, 'evaluated': len(rows), 'correct': correct,
                           'pending': forecasts - len(rows), 'successRate': correct / len(rows) if rows else None,
                           'alwaysUpRate': sum(r['actual'] == 'up' for r in rows) / len(rows) if rows else None,
                           'sessions': sessions, 'threshold': threshold}
    return result


def evaluate_all():
    at = datetime.now(timezone.utc)
    checked = 0
    with connect() as connection:
        rows = connection.execute('SELECT * FROM forecasts ORDER BY id').fetchall()
        histories = {r['code']: load(FOLDER / 'history' / (r['code'] + '.json')) for r in rows}
        for row in rows:
            for horizon in HORIZONS:
                if connection.execute('SELECT 1 FROM outcomes WHERE forecast_id=? AND horizon=?', (row['id'], horizon)).fetchone():
                    continue
                result = outcome(row, horizon, histories[row['code']], at)
                if result:
                    connection.execute('INSERT INTO outcomes VALUES (?,?,?,?,?,?,?,?)',
                        (row['id'], horizon, result['baseDate'], result['targetDate'], result['return'],
                         result['actual'], int(result['correct']), at.isoformat()))
                    checked += 1
    return {'updatedAt': at.isoformat(), 'newOutcomes': checked}


def public_status(code):
    if not stock(code):
        raise LookupError('Unknown constituent')
    with connect() as connection:
        rows = connection.execute('SELECT * FROM forecasts WHERE code=? ORDER BY id DESC LIMIT 100', (code,)).fetchall()
        entries = []
        for row in rows:
            outcomes = connection.execute('SELECT horizon,base_date,target_date,return_value,actual,correct,evaluated_at FROM outcomes WHERE forecast_id=?', (row['id'],)).fetchall()
            entries.append({'id': row['id'], 'code': code, 'issuedAt': row['issued_at'], 'version': row['version'],
                            'model': row['model'], 'snapshotHash': row['snapshot_hash'], **json.loads(row['content']),
                            'outcomes': {r['horizon']: dict(r) for r in outcomes}})
        return {'code': code, 'latest': entries[0] if entries else None, 'forecasts': entries,
                'evaluation': evaluation(connection, code), 'allStocksEvaluation': evaluation(connection),
                'rules': {'version': VERSION, 'baseline': '发布日之后首个交易日收盘；复权收盘收益',
                          'short': '此后5个交易日，涨跌阈值±1%', 'medium': '此后63个交易日，涨跌阈值±5%',
                          'frequency': '每只股票每天最多一份，两种期限分别计分，所有已到期预测计入'}}


def price_metrics(bars):
    closes = [b['adjustedClose'] for b in bars]
    result = {'completedSessions': len(closes), 'lastDate': bars[-1]['date'] if bars else None}
    for window in [20, 60]:
        if len(closes) >= window:
            sample = closes[-window:]
            result['average' + str(window)] = sum(sample) / window
            result['return' + str(window)] = sample[-1] / sample[0] - 1
    if len(closes) >= 21:
        returns = [closes[i] / closes[i - 1] - 1 for i in range(len(closes) - 20, len(closes))]
        mean = sum(returns) / len(returns)
        result['dailyVolatility20'] = math.sqrt(sum((r - mean) ** 2 for r in returns) / (len(returns) - 1))
    return result


def generate(code, *, automatic=False):
    from .reviews import require_watched
    require_watched(code)
    if not stock(code):
        raise LookupError('Unknown constituent')
    if not LOCK.acquire(blocking=False):
        raise ValueError('正在生成股票分析，请稍后重试。')
    try:
        stamp = datetime.now(timezone.utc)
        day = stamp.astimezone(HK).date().isoformat()
        automatic_quote = None
        if automatic:
            from .stock_automation import automatic_snapshot
            automatic_quote = automatic_snapshot(code, stamp)
        with connect() as connection:
            prior = connection.execute('SELECT id FROM forecasts WHERE code=? AND day=? AND version=?', (code, day, VERSION)).fetchone()
        if prior:
            return public_status(code)
        history = load(FOLDER / 'history' / (code + '.json'))
        history_refresh_failed = False
        cached = completed_bars(history, stamp)
        try:
            age = stamp - datetime.fromisoformat(history['updatedAt'])
        except (KeyError, TypeError, ValueError):
            age = timedelta.max
        if (not timedelta(0) <= age < timedelta(hours=1) or history.get('code') != code or len(cached) < 30
                or (stamp.astimezone(HK).date() - date.fromisoformat(cached[-1]['date'])).days > 7):
            try:
                history = refresh_history(code)
            except (OSError, ValueError):
                history_refresh_failed = True
        if history.get('code') != code:
            raise ValueError('价格资料的股票身份尚未核实。')
        bars = completed_bars(history, stamp)
        if len(bars) < 30 or (stamp.date() - datetime.fromisoformat(bars[-1]['date']).date()).days > 7:
            raise ValueError('可核对的近期复权价格不足，暂不能生成预测。')
        company = load(FOLDER / 'companies' / (code + '.json'))
        from .evidence_reviews import method_memory
        context = {'stock': stock(code), 'asOf': stamp.isoformat(), 'company': company,
                   'reviewLessons': method_memory('stocks', stamp.isoformat()),
                   'reviewLessonInstructions': '以历史复盘为候选检查清单，核对本股是否适用；尚未经后续样本验证，不自动改变权重或宣称准确率提高。',
                   'prices': bars[-80:], 'metrics': price_metrics(bars), 'priceSource': history.get('source'),
                   'priceFreshness': {'fetchedAt': history.get('updatedAt'), 'lastCompletedDate': bars[-1]['date'],
                                      'refreshFailed': history_refresh_failed},
                   'quote': automatic_quote or load(FOLDER / ('cn-quotes.json' if len(code) == 6 else 'quotes.json')).get('quotes', {}).get(code),
                   'evaluationRules': public_status(code)['rules'], 'historicalEvaluation': public_status(code)['evaluation']}
        # Bound report input to the two most recent periods, retaining all published line items.
        if context['company'].get('financials'):
            finance = context['company']['financials']
            dates = sorted({p['REPORT_DATE'][:10] for p in finance.get('periods', [])}, reverse=True)[:2]
            finance['statements'] = {k: [r for r in rows if r['date'] in dates] for k, rows in finance.get('statements', {}).items()}
        content = ForecastContent.model_validate(stock_view(context))
        content.summary = [' '.join(p.split()) for p in content.summary]
        if any(len(p) > 240 or not p for p in content.summary):
            raise ValueError('模型摘要格式不正确，请稍后重试。')
        issued_at = now()
        if automatic:
            issued = datetime.fromisoformat(issued_at)
            automatic_snapshot(code, issued)
            if issued.astimezone(HK).date().isoformat() != day:
                raise ValueError('生成跨越交易日，取消发布并等待下一次核对。')
        day = datetime.fromisoformat(issued_at).astimezone(HK).date().isoformat()
        snapshot_hash = hashlib.sha256(json.dumps(context, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
        saved_content = content.model_dump()
        saved_content['protocolVersion'] = PROTOCOL_VERSION
        saved_content['priceData'] = context['priceFreshness']
        saved_content['reviewChecks'] = context['reviewLessons']
        if automatic:
            saved_content['publicationMode'] = 'watched-stock-automatic'
            saved_content['tradingReceipt'] = {key: automatic_quote.get(key) for key in ('code', 'quotedAt', 'barAt', 'fetchedAt', 'source')}
        with connect() as connection:
            connection.execute('INSERT OR IGNORE INTO forecasts(code,day,version,issued_at,model,snapshot_hash,content) VALUES (?,?,?,?,?,?,?)',
                (code, day, VERSION, issued_at, MODEL, snapshot_hash, json.dumps(saved_content, ensure_ascii=False)))
        return public_status(code)
    finally:
        LOCK.release()
