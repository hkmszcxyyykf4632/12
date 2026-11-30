"""Separate, immutable pre-race forecasts and result-based post-race reviews."""
import hashlib
import json
import math
import re
import sqlite3
import threading
from contextlib import contextmanager
from datetime import date, datetime, timedelta, timezone
from typing import Literal
from urllib.parse import parse_qs, urlsplit

from pydantic import BaseModel, ConfigDict, Field

from .files import STATE, publish
from .racing import FOLDER, get_race, load, now
from .racing_local_forecast import MODEL, build_report
from .racing_pace import simulation
from .racing_preparation import assessment
from .racing_review_evidence import build_dossier
from .evidence_reviews import build_review, method_memory
from .sync_control import read_control

LOCK = threading.Lock()
FORECAST_LOCK = threading.Lock()


class Detail(BaseModel):
    model_config = ConfigDict(extra='forbid')
    title: str = Field(min_length=1, max_length=40)
    text: str = Field(min_length=1, max_length=800)


class Content(BaseModel):
    model_config = ConfigDict(extra='forbid')
    summary: list[str] = Field(min_length=2, max_length=3)
    pick: str | None
    shortlist: list[str] = Field(max_length=3)
    details: list[Detail] = Field(min_length=1, max_length=5)


@contextmanager
def connect():
    STATE.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(STATE / 'racing-analysis.sqlite3', timeout=15)
    db.row_factory = sqlite3.Row
    db.execute('''CREATE TABLE IF NOT EXISTS reports (
        race_id TEXT NOT NULL, phase TEXT NOT NULL, issued_at TEXT NOT NULL,
        model TEXT NOT NULL, snapshot_hash TEXT NOT NULL, content TEXT NOT NULL,
        PRIMARY KEY(race_id,phase))''')
    db.execute('''CREATE TABLE IF NOT EXISTS fact_amendments (
        id INTEGER PRIMARY KEY AUTOINCREMENT, race_id TEXT NOT NULL, issued_at TEXT NOT NULL,
        original_report_hash TEXT NOT NULL, reason TEXT NOT NULL, facts_hash TEXT NOT NULL,
        content TEXT NOT NULL, UNIQUE(race_id, original_report_hash, facts_hash))''')
    db.execute("""CREATE TRIGGER IF NOT EXISTS fact_amendments_no_update BEFORE UPDATE ON fact_amendments
        BEGIN SELECT RAISE(ABORT, 'Fact amendments are append-only'); END""")
    db.execute("""CREATE TRIGGER IF NOT EXISTS fact_amendments_no_delete BEFORE DELETE ON fact_amendments
        BEGIN SELECT RAISE(ABORT, 'Fact amendments are append-only'); END""")
    try:
        with db:
            yield db
    finally:
        db.close()


def check_phase(race, phase, at):
    if phase == 'post':
        if race['status'] != 'finished' or race.get('resultOfficial') is not True or not any(e.get('place') == 1 for e in race['entries']):
            raise ValueError('正式赛果尚未发布，暂不能生成赛后评价。')
    elif phase == 'pre':
        if race['status'] != 'scheduled' or not race.get('offTime') or at >= datetime.fromisoformat(race['offTime']):
            raise ValueError('已到开赛时间，不能新增赛前预测。')
    else:
        raise ValueError('分析类型不正确。')


def validate_content(value, race, phase):
    report = Content.model_validate(value)
    report.summary = [' '.join(p.split()) for p in report.summary]
    if any(not p or len(p) > 220 for p in report.summary):
        raise ValueError('分析摘要过长，请重新生成。')
    visible_text = '\n'.join(report.summary + [d.title + '\n' + d.text for d in report.details])
    if re.search(r'(?:priorPrediction|historicalEvaluation|profileCoverage|horseId|raceId|snapshotHash)|[?？]\s*(?:实为|應為|应为)', visible_text):
        raise ValueError('分析包含内部字段或草稿更正，请改成已核实的中文成稿。')
    active = {e['id'] for e in race['entries'] if not e.get('withdrawn')}
    if phase == 'pre':
        if report.pick not in active or report.pick not in report.shortlist or len(set(report.shortlist)) != len(report.shortlist) or any(p not in active for p in report.shortlist):
            raise ValueError('预测马匹与本场有效名单不一致。')
    elif report.pick is not None or report.shortlist:
        raise ValueError('赛后评价不能新增赛前选项。')
    return report.model_dump()


def validate_factual_claims(content, context):
    if context.get('phase') != 'pre':
        return content
    prose = '\n'.join(content['summary'] + [d['text'] for d in content['details']])
    has_win = any(pool.get('type') == 'WIN' and pool.get('quotes') for pool in context.get('marketSnapshot', {}).get('pools', []))
    if has_win and re.search(r'(?:暂[无無]|暫無|[没沒]有|尚[无無])(?:[赛賽]前|即[时時])?[独獨][赢贏][赔賠]率(?!的?(?:[走历歷]|路[径徑]))', prose):
        raise ValueError('本场已有经身份及时间核对的独赢报价，不得写暂无赛前独赢赔率；缺少完整走势不等于没有报价。')
    if re.search(r'本站(?:尚)?未保存本[场場][赛賽]前[预預][测測]', prose):
        raise ValueError('当前正在发布本场赛前预测，不得写本站未保存本场赛前预测。')
    return content


def model_report(context, race, phase):
    return validate_factual_claims(validate_content(build_report(context), race, phase), context)


def outcome(report, race):
    if race.get('status') != 'finished':
        return {'status': 'pending'}
    content = json.loads(report['content']) if isinstance(report.get('content'), str) else report
    pick = next((e for e in race['entries'] if e['id'] == content.get('pick')), None)
    if not pick or pick.get('withdrawn'):
        return {'status': 'void', 'reason': '首选退出或尚无法核对出赛身份'}
    return {'status': 'evaluated', 'position': pick.get('position'), 'win': pick.get('place') == 1,
            'top3': pick.get('place') is not None and 1 <= pick['place'] <= 3}


def public_status(ident):
    race = get_race(ident)
    with connect() as db:
        rows = db.execute('SELECT * FROM reports WHERE race_id=?', (ident,)).fetchall()
        all_pre = db.execute("SELECT * FROM reports WHERE phase='pre'").fetchall()
        amendments = db.execute('SELECT * FROM fact_amendments WHERE race_id=? ORDER BY id', (ident,)).fetchall()
    reports = {r['phase']: {'issuedAt': r['issued_at'], 'model': r['model'], 'snapshotHash': r['snapshot_hash'],
                           **json.loads(r['content'])} for r in rows}
    if 'pre' in reports and amendments:
        reports['pre']['amendments'] = [
            {'id': r['id'], 'issuedAt': r['issued_at'], 'originalReportHash': r['original_report_hash'],
             'reason': r['reason'], **json.loads(r['content'])} for r in amendments]
    if race.get('status') == 'finished' and race.get('resultOfficial') is True and any(e.get('place') == 1 for e in race['entries']):
        if 'post' in reports:
            reports['legacyPost'] = reports['post']
        reports['post'] = build_review('racing', ident, build_dossier(race, reports.get('pre')))
    grades = [outcome(dict(r), load(FOLDER / 'races' / (r['race_id'] + '.json'))) for r in all_pre]
    evaluated = [g for g in grades if g['status'] == 'evaluated']
    totals = {'published': len(grades), 'evaluated': len(evaluated), 'wins': sum(g['win'] for g in evaluated),
              'top3': sum(g['top3'] for g in evaluated), 'pending': sum(g['status'] == 'pending' for g in grades),
              'void': sum(g['status'] == 'void' for g in grades)}
    totals['successRate'] = totals['wins'] / len(evaluated) if evaluated else None
    publication = forecast_state(race, reports.get('pre', {}).get('issuedAt'), load(STATE / 'racing-forecast-failures.json').get(ident))
    return {'raceId': ident, 'reports': reports, 'evaluation': totals, 'publication': publication,
            'outcome': outcome(reports['pre'], race) if 'pre' in reports else None}


def market_snapshot(race, at):
    """Bind cached HKJC quotes to this card and an observed pre-race time."""
    def timestamp(value):
        try:
            parsed = datetime.fromisoformat(str(value).replace('Z', '+00:00'))
            return parsed if parsed.tzinfo is not None else None
        except ValueError:
            return None

    snapshot = {'raceId': race.get('id'), 'asOf': at.isoformat(), 'offTime': race.get('offTime'),
                'source': race.get('source'), 'status': 'unavailable', 'pools': [],
                'missingPools': ['WIN', 'PLA', 'QIN'],
                'notes': ['保存报价不是完整赔率路径；首次收录不是官方开盘价，不能据此推断资金流。']}
    identity = re.fullmatch(r'(\d{4}-\d{2}-\d{2})-(ST|HV)-(\d+)', race.get('id', ''))
    off = timestamp(race.get('offTime'))
    source = urlsplit(race.get('source') or '')
    query = parse_qs(source.query)
    if not identity or not off or race.get('status') != 'scheduled' or at >= off:
        return snapshot
    day, course, number = identity.groups()
    if (race.get('date') != day or race.get('course', course) != course or str(race.get('raceNo', number)) != number
            or source.hostname != 'racing.hkjc.com' or not source.path.endswith('/racecard')
            or query.get('racedate', [''])[0].replace('/', '-') != day
            or query.get('Racecourse') != [course] or query.get('RaceNo') != [number]):
        return snapshot
    active = {}
    for entry in race.get('entries', []):
        no = str(entry.get('number', ''))
        if not entry.get('withdrawn') and no.isdigit():
            no = str(int(no))
            if no in active:
                return snapshot
            active[no] = {'id': entry['id'], 'number': no, 'name': entry.get('name')}
    for pool in race.get('pools', []):
        kind = pool.get('type')
        checked, updated = timestamp(pool.get('checkedAt')), timestamp(pool.get('sourceUpdatedAt'))
        if (kind not in snapshot['missingPools'] or pool.get('raceId', race['id']) != race['id']
                or not checked or not updated or not updated <= checked <= at or checked >= off):
            continue
        quotes, seen = [], set()
        for quote in pool.get('quotes', []):
            bits = str(quote.get('combination', '')).split(',')
            if any(not bit.isdigit() for bit in bits):
                continue
            bits = sorted((str(int(bit)) for bit in bits), key=int)
            if len(bits) != (2 if kind == 'QIN' else 1) or len(set(bits)) != len(bits) or any(bit not in active for bit in bits):
                continue
            combination = ','.join(bits)
            try:
                price = float(quote.get('value'))
            except (TypeError, ValueError):
                continue
            if not math.isfinite(price) or price <= 0 or combination in seen:
                continue
            seen.add(combination)
            quotes.append({'combination': combination, 'value': str(quote['value']), 'horses': [active[bit] for bit in bits]})
        if quotes:
            snapshot['pools'].append({'type': kind, 'checkedAt': pool['checkedAt'], 'sourceUpdatedAt': pool['sourceUpdatedAt'],
                                      'retained': bool(pool.get('quoteRetained')), 'stale': (at - checked).total_seconds() > 180,
                                      'quotes': quotes})
            snapshot['missingPools'].remove(kind)
    if snapshot['pools']:
        snapshot['status'] = 'available'
    return snapshot


def append_fact_amendment(ident, reason):
    """Append an attributed factual correction without changing the original forecast."""
    if not isinstance(reason, str) or not reason.strip() or len(reason) > 2000:
        raise ValueError('请提供明确的事实更正原因（2000字以内）。')
    if not read_control()['enabled']:
        raise ValueError('同步已暂停，暂不发布事实更正。')
    race = get_race(ident)
    at = datetime.now(timezone.utc)
    check_phase(race, 'pre', at)
    market = market_snapshot(race, at)
    with connect() as db:
        original = db.execute("SELECT * FROM reports WHERE race_id=? AND phase='pre'", (ident,)).fetchone()
        if original is None:
            raise ValueError('本场没有已保存的赛前预测可更正。')
        report_hash = hashlib.sha256(json.dumps(dict(original), ensure_ascii=False, sort_keys=True).encode()).hexdigest()
        facts = {'marketSnapshot': market, 'preparationSnapshot': json.loads(original['content']).get('preparationSnapshot')}
        stable = {**facts, 'marketSnapshot': {k: v for k, v in market.items() if k != 'asOf'}, 'reason': reason.strip()}
        facts_hash = hashlib.sha256(json.dumps(stable, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
        check_phase(get_race(ident), 'pre', datetime.now(timezone.utc))
        if not read_control()['enabled']:
            raise ValueError('同步已暂停，本次事实更正未发布。')
        db.execute('INSERT OR IGNORE INTO fact_amendments (race_id,issued_at,original_report_hash,reason,facts_hash,content) VALUES (?,?,?,?,?,?)',
                   (ident, at.isoformat(), report_hash, reason.strip(), facts_hash, json.dumps(facts, ensure_ascii=False)))
    return public_status(ident)


def generate(ident, phase: Literal['pre', 'post'], *, prepared_content=None, prepared_by=None):
    if prepared_content is not None and (phase != 'pre' or not isinstance(prepared_by, str) or not prepared_by.strip() or len(prepared_by) > 120):
        raise ValueError('已核对稿件仅用于赛前发布，并须注明分析来源。')
    if prepared_content is None and prepared_by is not None:
        raise ValueError('请同时提供已核对稿件。')
    if not LOCK.acquire(blocking=False):
        raise ValueError('正在生成赛马分析，请稍后再试。')
    try:
        race = get_race(ident)
        prior = public_status(ident)
        if phase == 'post':
            check_phase(race, phase, datetime.now(timezone.utc))
            prior['reports']['post'] = build_review('racing', ident, build_dossier(race, prior['reports'].get('pre')), generate=True)
            return prior
        if phase in prior['reports']:
            return prior
        if not read_control()['enabled']:
            raise ValueError('同步已暂停，暂不生成赛前预测。')
        check_phase(race, phase, datetime.now(timezone.utc))
        horses = []
        for entry in race['entries']:
            if entry.get('withdrawn'):
                continue
            cached = load(FOLDER / 'horses' / (entry['id'] + '.json'))
            # History used in a prediction must precede the race date.
            if phase == 'pre':
                cached['records'] = sorted((r for r in cached.get('records', []) if isinstance(r.get('date'), str) and r['date'] < race['date']), key=lambda r: r['date'], reverse=True)[:20]
            research = load(FOLDER / 'research' / (entry['id'] + '.json'))
            workouts = research.get('workouts', {})
            cutoff = race['date'] if phase == 'pre' else now()[:10]
            research_context = {'workouts': [r for r in workouts.get('records', []) if r['date'] < cutoff][:30],
                                'workoutsFetchedAt': workouts.get('fetchedAt'), 'workoutsSource': workouts.get('source'),
                                'sectionals': [r for r in research.get('sectionals', []) if r['date'] < cutoff][:3],
                                'coverage': 'Only cached official records; missing is not zero. Same-day workouts excluded when publication time is unknown.'}
            horses.append({'research': research_context, 'id': entry['id'], 'name': entry['name'], 'profile': cached.get('profile'),
                           'pedigree': cached.get('pedigree'), 'records': cached.get('records', [])[:20],
                           'updatedAt': cached.get('updatedAt'), 'source': cached.get('source')})
        coverage = sum(bool(h.get('profile')) for h in horses)
        if phase == 'pre' and coverage < max(1, math.ceil(len(horses) / 2)):
            raise ValueError(f'本场马匹档案仍在同步：已有 {coverage}/{len(horses)} 匹，需要至少 {max(1, math.ceil(len(horses) / 2))} 匹，稍后再生成预测。')
        preparation = assessment(ident)
        preparation['runners'] = [{k: v for k, v in r.items() if k != 'workouts'} for r in preparation.get('runners', [])]
        market = market_snapshot(race, datetime.now(timezone.utc))
        model_race = {k: v for k, v in race.items() if k not in {'pools', 'dividends'}}
        model_race['entries'] = [{k: v for k, v in entry.items() if k != 'winOdds'} for entry in race['entries']]
        if market['pools']:
            model_race['pools'] = market['pools']
        context = {'phase': phase, 'asOf': now(), 'race': model_race, 'marketSnapshot': market, 'horses': horses,
                   'reviewLessons': method_memory('racing', race['offTime']),
                   'reviewLessonInstructions': '历史复盘仅提供已有证据支持的候选检查项，请逐项判断本场是否适用；不是已验证的权重或胜率，不将历史赛果当作普遍规律，不自动提高评分。',
                   'preparation': preparation,
                   'paceSimulation': simulation(ident),
                   'paceInstructions': '步速模拟是本站按往绩构建的情景假设，不是官方预测或实测速度。结合前领马数量、档位、近期沿途走位与末段追前位数，说明首选和关注马在偏慢、正常、偏快步速下的受惠条件及风险。资料不足的马不补造跑法。赛后仅在hasPregame为真时对照原模拟；retrospective是事后按赛前往绩重建，不作为曾发布预测或命中率。摘要简短，跑法依据和情景差异放入详情。',
                   'profileCoverage': {'available': coverage, 'total': len(horses)},
                   'priorPrediction': prior['reports'].get('pre'), 'historicalEvaluation': prior['evaluation']}
        content = (validate_factual_claims(validate_content(prepared_content, race, phase), context)
                   if prepared_content is not None else model_report(context, race, phase))
        # A model call can finish after the off time; that answer must never become a pre-race record.
        latest = get_race(ident)
        check_phase(latest, phase, datetime.now(timezone.utc))
        if not read_control()['enabled']:
            raise ValueError('同步已暂停，本次赛前预测未发布。')
        content = validate_content(content, latest, phase)
        content['profileCoverage'] = context['profileCoverage']
        if phase == 'pre':
            content['preparationSnapshot'] = preparation
            content['marketSnapshot'] = market
            content['runnerSnapshot'] = [{k: h.get(k) for k in ('id', 'number', 'name')} for h in race.get('entries', []) if h.get('id') in content.get('shortlist', [])]
            content['reviewChecks'] = context['reviewLessons']
        digest = hashlib.sha256(json.dumps(context, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
        with connect() as db:
            db.execute('INSERT OR IGNORE INTO reports VALUES (?,?,?,?,?,?)',
                       (ident, phase, now(), prepared_by.strip() if prepared_content is not None else MODEL, digest, json.dumps(content, ensure_ascii=False)))
        return public_status(ident)
    finally:
        LOCK.release()


def forecast_state(race, issued_at=None, failure=None, at=None):
    """Publication coverage is distinct from worker health and prediction accuracy."""
    at = at or datetime.now(timezone.utc)
    hk = timezone(timedelta(hours=8))
    deadline = datetime.combine(date.fromisoformat(race['date']) - timedelta(days=1), datetime.min.time(), hk) + timedelta(hours=18)
    try:
        off = datetime.fromisoformat(race.get('offTime') or '')
        if off.tzinfo is None:
            off = None
    except ValueError:
        off = None
    closed = race.get('status') in {'finished', 'provisional', 'live', 'running'} or (off is not None and at >= off)
    if race.get('status') == 'cancelled':
        status, message = 'cancelled', '赛事已取消。'
    elif issued_at:
        status, message = 'published', '赛前预测已封存。'
    elif closed:
        status, message = 'missed', '本场开跑前未发布预测，不补写赛前记录，不计入命中率。'
    elif failure:
        status, message = 'blocked', failure['message']
    else:
        status, message = 'pending', '等待排位及有效往绩核对，自动任务会继续处理。'
    return {'raceId': race['id'], 'status': status, 'message': message, 'issuedAt': issued_at,
            'deadline': deadline.isoformat(), 'overdue': not issued_at and status != 'cancelled' and at >= deadline,
            'lastFailureAt': (failure or {}).get('at'), 'lastFailureCode': (failure or {}).get('code')}


def record_forecast_failure(ident, error):
    # Publish only bounded, known local validation messages; no raw provider errors or credentials.
    message = str(error)
    allowed = ('赛前有效赛绩不足：', '本场马匹档案仍在同步：', '同步已暂停', '本地模型只用于', '资料时间不明确')
    if isinstance(error, ValueError) and message.startswith(allowed):
        code, message = 'insufficient_data' if message.startswith(allowed[:2]) else 'validation', message[:300]
    else:
        code, message = 'generation_failed', '本场预测生成未完成；保留失败记录并自动重试。'
    path = STATE / 'racing-forecast-failures.json'
    failures = load(path)
    failures[ident] = {'at': now(), 'code': code, 'message': message}
    publish(path, failures)


def audit_forecast_coverage(at=None):
    """Retain recent missed meetings even when today's generation batch has no cards."""
    at = at or datetime.now(timezone.utc)
    today = at.astimezone(timezone(timedelta(hours=8))).date()
    earliest = (today - timedelta(days=14)).isoformat()
    with connect() as db:
        issued = {r['race_id']: r['issued_at'] for r in db.execute("SELECT race_id, issued_at FROM reports WHERE phase='pre'")}
    failures = load(STATE / 'racing-forecast-failures.json')
    meetings = {}
    for path in sorted((FOLDER / 'races').glob('*.json')):
        race = load(path)
        if not race.get('id') or not race.get('date') or race['date'] < earliest:
            continue
        key = race['id'].rsplit('-', 1)[0]
        meeting = meetings.setdefault(key, {'id': key, 'date': race['date'], 'course': race.get('courseName'), 'races': []})
        meeting['races'].append(forecast_state(race, issued.get(race['id']), failures.get(race['id']), at))
    for meeting in meetings.values():
        rows = meeting['races']
        meeting.update(total=sum(r['status'] != 'cancelled' for r in rows),
                       **{status: sum(r['status'] == status for r in rows) for status in ('published', 'pending', 'blocked', 'missed', 'cancelled')},
                       overdue=sum(r['overdue'] for r in rows))
    value = {'updatedAt': at.isoformat(), 'model': MODEL, 'historyFrom': earliest,
             'target': '赛马日前一天18:00（香港时间）检查全场预测；排位未公布或有效往绩不足时记录原因并继续重试。',
             'meetings': sorted(meetings.values(), key=lambda m: m['id'], reverse=True)}
    publish(FOLDER / 'forecast-status.json', value)
    return value


def sync_forecasts(race_date=None, limit=12, at=None):
    """Publish missing pre-race reports for today's and tomorrow's Hong Kong cards."""
    if race_date is not None:
        race_date = date.fromisoformat(race_date).isoformat()
    if limit < 1:
        raise ValueError('预测场数必须大于零。')
    result = {'cards': 0, 'generated': 0, 'existing': 0, 'attempted': 0, 'failed': [], 'published': [], 'paused': False}
    if not FORECAST_LOCK.acquire(blocking=False):
        return {**result, 'busy': True}
    batch_db = None
    try:
        STATE.mkdir(parents=True, exist_ok=True)
        batch_db = sqlite3.connect(STATE / 'racing-forecast-batch.sqlite3', timeout=0)
        try:
            batch_db.execute('BEGIN IMMEDIATE')
        except sqlite3.OperationalError as error:
            if error.sqlite_errorcode in {sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED}:
                return {**result, 'busy': True}
            raise
        at = at or datetime.now(timezone.utc)
        if not read_control()['enabled']:
            audit_forecast_coverage(at)
            return {**result, 'paused': True}
        today = at.astimezone(timezone(timedelta(hours=8))).date()
        dates = {race_date} if race_date else {today.isoformat(), (today + timedelta(days=1)).isoformat()}
        with connect() as db:
            existing = {row['race_id'] for row in db.execute("SELECT race_id FROM reports WHERE phase='pre'")}
        attempts_path = STATE / 'racing-forecast-attempts.json'
        attempts = load(attempts_path)
        races = [load(path) for path in (FOLDER / 'races').glob('*.json')]
        races = sorted((r for r in races if r.get('date') in dates), key=lambda r: (attempts.get(r.get('id'), ''), r.get('offTime') or '', r.get('id') or ''))
        result['cards'] = len(races)
        for race in races:
            ident = race.get('id')
            if not ident:
                continue
            if ident in existing:
                result['existing'] += 1
                continue
            if race.get('status') != 'scheduled':
                continue
            try:
                check_phase(race, 'pre', at)
            except (ValueError, TypeError) as error:
                result['failed'].append({'raceId': ident, 'message': str(error)})
                continue
            if result['attempted'] >= limit:
                break
            if not read_control()['enabled']:
                result['paused'] = True
                break
            result['attempted'] += 1
            attempts[ident] = now()
            publish(attempts_path, attempts)
            try:
                report = generate(ident, 'pre')['reports']['pre']
                result['published'].append({'raceId': ident, 'issuedAt': report['issuedAt']})
                result['generated'] += 1
            except Exception as error:
                record_forecast_failure(ident, error)
                result['failed'].append({'raceId': ident, 'message': str(error)})
        coverage = audit_forecast_coverage(at)
        result['coverage'] = [{'meetingId': m['id'], 'total': m['total'], 'published': m['published'], 'missed': m['missed'], 'overdue': m['overdue']} for m in coverage['meetings']]
        return result
    finally:
        if batch_db is not None:
            batch_db.close()
        FORECAST_LOCK.release()
