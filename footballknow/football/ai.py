"""Archived analysis formats and local team-match commentary."""
import ipaddress
import socket
import urllib.parse
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Annotated, Final, Literal

from pydantic import BaseModel, ConfigDict, Field, SecretStr, StringConstraints

from .analysis import analyze_next
from .files import ROOT, STATE, publish
from .leagues import league_path

DEEPSEEK_URL: Final = 'https://api.deepseek.com'
DEEPSEEK_MODEL: Final = 'deepseek-flash'
SummaryParagraph = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=240, pattern=r'^[^\r\n]+$')]


class AnalysisDetail(BaseModel):
    model_config = ConfigDict(frozen=True, extra='forbid')
    title: str = Field(min_length=1, max_length=40)
    text: str = Field(min_length=1, max_length=900)


class AnalysisContent(BaseModel):
    model_config = ConfigDict(frozen=True, extra='forbid')
    pick: Literal['H', 'D', 'A']
    summary: list[SummaryParagraph] = Field(min_length=2, max_length=3)
    details: list[AnalysisDetail] = Field(min_length=1, max_length=5)


class AISettings(BaseModel):
    model_config = ConfigDict(frozen=True)
    baseUrl: str = Field(default=DEEPSEEK_URL, max_length=500)
    model: str = Field(default=DEEPSEEK_MODEL, max_length=120)
    apiKey: SecretStr = Field(default_factory=lambda:SecretStr(''))


class PublicAISettings(BaseModel):
    model_config = ConfigDict(frozen=True)
    baseUrl: str
    model: str
    configured: bool


class AIResult(BaseModel):
    model_config = ConfigDict(frozen=True)
    league: str = 'epl'
    teamId: int
    fixtureId: str
    generatedAt: str
    snapshotAt: str
    model: str
    rulesVersion: str
    text: str
    pick: Literal['H', 'D', 'A'] | None = None
    summary: list[SummaryParagraph] = Field(default_factory=list, max_length=3)
    details: list[AnalysisDetail] = Field(default_factory=list, max_length=5)


@dataclass(frozen=True, slots=True)
class Endpoint:
    host: str
    path: str
    address: str


def endpoint_for(base: str) -> Endpoint:
    url = urllib.parse.urlsplit(base.strip())
    if url.scheme != 'https' or not url.hostname or url.username or url.password or url.query or url.fragment or url.port not in (None, 443):
        raise ValueError('请输入不含账号、参数的公网 HTTPS API 地址。')
    resolved = socket.getaddrinfo(url.hostname, 443, type=socket.SOCK_STREAM)
    addresses = [str(item[4][0]) for item in resolved]
    if not addresses or any(not ipaddress.ip_address(address).is_global for address in addresses):
        raise ValueError('AI 服务必须使用公网地址，不能连接本机或内网。')
    path = url.path.rstrip('/')
    if not path.endswith('/chat/completions'):
        path += '/chat/completions'
    return Endpoint(host=url.hostname, path=path or '/chat/completions', address=addresses[0])


def settings() -> AISettings:
    path = STATE / 'ai-settings.json'
    return AISettings.model_validate_json(path.read_text(encoding='utf-8')) if path.exists() else AISettings()


def public_settings() -> PublicAISettings:
    config = settings()
    return PublicAISettings(baseUrl=config.baseUrl, model=config.model,
                            configured=bool(config.baseUrl and config.model and config.apiKey.get_secret_value()))


def save_settings(incoming: AISettings) -> PublicAISettings:
    previous = settings()
    endpoint_for(incoming.baseUrl)
    key = incoming.apiKey.get_secret_value().strip()
    if not key:
        if incoming.baseUrl.rstrip('/') != previous.baseUrl.rstrip('/'):
            raise ValueError('更换服务地址时请同时填写该服务的 API 密钥。')
        key = previous.apiKey.get_secret_value()
    if not incoming.model.strip() or not key or len(key) > 4000 or '\n' in key or '\r' in key:
        raise ValueError('请填写模型名称和有效的 API 密钥。')
    publish(STATE / 'ai-settings.json', {'baseUrl':incoming.baseUrl.strip(), 'model':incoming.model.strip(), 'apiKey':key})
    return public_settings()


def analysis_rules() -> str:
    custom = STATE / 'analysis-rules.json'
    if custom.exists():
        return RuleText.model_validate_json(custom.read_text(encoding='utf-8')).text
    return (ROOT / 'analysis-rules.txt').read_text(encoding='utf-8')


class RuleText(BaseModel):
    model_config = ConfigDict(frozen=True)
    text: str = Field(min_length=80, max_length=16000)


def save_rules(rules: RuleText) -> None:
    publish(STATE / 'analysis-rules.json', rules.model_dump(mode='json'))


def cached_analysis(team_id: int, league: str = 'epl') -> AIResult | None:
    path = league_path(STATE, league) / 'analyses' / f'{team_id}.json'
    return AIResult.model_validate_json(path.read_text(encoding='utf-8')) if path.exists() else None



def team_brief(report, league):
    """Use only the exact fixture and its sealed pre-match report or verified current line."""
    from . import football_forecasts as forecasts
    from .match_centre_research import same_fixture

    match = report.match
    if match is None or not match.kickoff:
        return None
    at = datetime.now(timezone.utc)
    fixture = match.model_dump(mode='json')
    rows = [r for r in forecasts.daily_rows() if same_fixture(r, fixture, league)]
    if len(rows) != 1:
        return None
    row = rows[0]
    if not forecasts.supported(row):
        return None
    with forecasts.connect() as db:
        sealed = forecasts.reports_for(row, db)
    current = forecasts.quote_for(row, at) if forecasts.pregame(row, at) else None
    stored = sealed.get('final') or sealed.get('initial') or {}
    issued_quote = stored.get('quote') or {}
    lines = []
    if current:
        team = (row['teams']['home'].get('label') or match.home)
        line = current['line']
        handicap = '平手' if line == 0 else ('让' if line < 0 else '受让') + f'{abs(line):g}球'
        lines.append(f"{current['provider']}：{team}{handicap}，主队{current['prices']['H']:.2f}，客队{current['prices']['A']:.2f}。")
    if stored:
        label = '临场版' if sealed.get('final') else '初版'
        origin = issued_quote.get('provider') or '未记录公司'
        lines.append(f"{label}赛前预测采用{origin}。" + ' '.join(stored.get('summary', [])[:1]))
    elif current:
        lines.append('已记录这次赛前报价。本场尚无已封存的变盘预测。')
    else:
        return None
    details = []
    if current:
        details.append({'title': '盘口来源及时间', 'text': f"{current['source']} · {current['fetchedAt']}"})
    details.extend((stored.get('details') or [])[:3])
    return AIResult(league=league, teamId=report.team.id, fixtureId=match.id,
        generatedAt=(current or {}).get('fetchedAt') or stored['issuedAt'],
        snapshotAt=stored.get('issuedAt') or current['fetchedAt'],
        model=(stored.get('model') or '峰弈盘口观察'), rulesVersion='fixture-market-v1',
        text='\n\n'.join(lines), summary=lines,
        details=[AnalysisDetail(title=d['title'][:40], text=d['text'][:900]) for d in details if d.get('title') and d.get('text')])


def generate_analysis(team_id: int, league: str = 'epl') -> AIResult:
    report = analyze_next(team_id, league)
    brief = team_brief(report, league)
    if brief is None:
        raise ValueError('这场比赛尚无已核对的澳门／马会盘口或已封存预测。')
    return brief
