"""Small, source-linked excerpts of completed audits for past-performance rows."""
import json
import re
from datetime import datetime, timezone
from typing import Literal

from pydantic import Field, ValidationError

from .files import STATE
from .statistics_models import Frozen


class Source(Frozen):
    id: str
    title: str = ''
    url: str = ''


class Fact(Frozen):
    id: str
    sourceIds: list[str] = Field(default_factory=list)


class Finding(Frozen):
    title: str = ''
    explanation: str = ''
    evidenceIds: list[str] = Field(default_factory=list)
    nextCheck: str = ''
    category: str = ''


class Original(Frozen):
    stage: str = ''
    pick: str | None = None
    shortlist: list[str] = Field(default_factory=list)


class Dossier(Frozen):
    domain: str
    identity: str
    original: Original | None = None
    facts: list[Fact] = Field(default_factory=list)
    sources: list[Source] = Field(default_factory=list)


class SavedReview(Frozen):
    generatedAt: datetime
    summary: list[str]
    drivers: list[Finding] = Field(default_factory=list)
    lessons: list[Finding] = Field(default_factory=list)
    evidenceSnapshot: Dossier


class Brief(Frozen):
    identity: str
    generatedAt: datetime
    summary: str
    finding: str
    nextCheck: str
    category: str
    stage: str
    pick: str | None
    shortlist: list[str]
    sources: list[Source]
    horseComments: dict[str, str] = Field(default_factory=dict)


class BriefIndex(Frozen):
    updatedAt: datetime
    records: list[Brief]


def archived_comments(snapshot):
    from .racing_commentary import race_reading
    for runner in (snapshot.get('raceContext') or {}).get('entries', []):
        if runner.get('running') or runner.get('withdrawn'):
            continue
        head = f"{runner.get('number', '')}号 {runner['name']}（{runner['id'].rsplit('_', 1)[-1]}）："
        for fact in snapshot.get('facts', []):
            text = fact.get('text') or ''
            if not text.startswith(head):
                continue
            if fact.get('category') in ('running', 'result'):
                match = re.search(r'沿途走位 ([0-9 ,，、-]+)(?:；|。|$)', text)
                if match:
                    runner['running'] = match[1]
                gap = re.search(r'头马距离 ([^；。]+)', text)
                if gap:
                    runner['margin'] = gap[1]
    return {x['horseId']: x['text'] for x in race_reading(snapshot)['sections'] if x.get('horseId')}


def read_briefs(domain: Literal['football', 'racing']) -> BriefIndex:
    """Read saved audits only; a history table must not trigger model calls."""
    latest = {}
    for path in (STATE / 'evidence-reviews' / domain).glob('*/*.json'):
        try:
            raw = json.loads(path.read_bytes())
            review = SavedReview.model_validate(raw)
        except (OSError, ValueError, ValidationError):
            continue
        dossier = review.evidenceSnapshot
        if dossier.domain != domain or not review.summary:
            continue
        previous = latest.get(dossier.identity)
        rank = (bool(dossier.original and dossier.original.stage == 'final'), review.generatedAt)
        if previous and previous[0] >= rank:
            continue
        driver = next((v for v in review.drivers if v.explanation and v.evidenceIds), None)
        lesson = next((v for v in review.lessons if v.nextCheck and v.evidenceIds), None)
        evidence = set((driver.evidenceIds if driver else []) + (lesson.evidenceIds if lesson else []))
        source_ids = {s for f in dossier.facts if f.id in evidence for s in f.sourceIds}
        original = dossier.original or Original()
        brief = Brief(identity=dossier.identity, generatedAt=review.generatedAt,
            summary=review.summary[0], finding=driver.explanation if driver else '',
            nextCheck=lesson.nextCheck if lesson else '', category=lesson.category if lesson else '',
            stage=original.stage, pick=original.pick, shortlist=original.shortlist,
            horseComments=archived_comments(raw['evidenceSnapshot']) if domain == 'racing' else {},
            sources=[s for s in dossier.sources if s.id in source_ids and s.url.startswith(('https://', 'http://'))])
        latest[dossier.identity] = (rank, brief)
    return BriefIndex(updatedAt=datetime.now(timezone.utc), records=[v[1] for v in latest.values()])
