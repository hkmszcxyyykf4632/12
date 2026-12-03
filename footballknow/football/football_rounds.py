"""Source-attributed round numbers; postponed fixtures retain their original round."""
from datetime import datetime, timedelta, timezone
from typing import Final
from time import sleep
from urllib.parse import urlencode

from pydantic import Field, ValidationError

from .files import PUBLIC, publish
from .match_details import canonical
from .match_research import load
from .statistics_models import Frozen
from .ucl import fetch_json

IDS: Final = {'epl': '4328', 'laliga': '4335', 'seriea': '4332', 'bundesliga': '4331', 'ucl': '4480'}
BASE: Final = 'https://www.thesportsdb.com/api/v1/json/123/eventsround.php'
SEARCH: Final = 'https://www.thesportsdb.com/api/v1/json/123/searchevents.php'


class Event(Frozen):
    idEvent: str
    idLeague: str
    strSeason: str
    intRound: str
    strHomeTeam: str
    strAwayTeam: str
    dateEvent: str
    strTimestamp: str | None = None
    strStatus: str | None = None
    intHomeScore: str | int | None = None
    intAwayScore: str | int | None = None


class Response(Frozen):
    events: list[Event] | None = Field(default_factory=list)


class RoundEntry(Frozen):
    id: str
    league: str
    season: str
    round: int
    home: str
    away: str
    date: str
    status: str
    source: str
    kickoff: str = ''
    homeGoals: int | None = Field(default=None, strict=True, ge=0, le=30)
    awayGoals: int | None = Field(default=None, strict=True, ge=0, le=30)
    updatedAt: str = ''


def read_entries(path=None) -> list[RoundEntry]:
    entries = []
    for row in load(path or PUBLIC / 'football-rounds.json').get('records', []):
        try:
            entries.append(RoundEntry.model_validate(row))
        except ValidationError:
            continue
    return entries


def event_entry(e: Event, league: str, at: datetime, source: str) -> RoundEntry:
    def goals(value):
        text = str(value)
        return int(text) if text.isdigit() and 0 <= int(text) <= 30 else None
    kickoff = ''
    if e.strTimestamp:
        try:
            time = datetime.fromisoformat(e.strTimestamp.replace('Z', '+00:00'))
            # SportsDB timestamps use UTC, including responses without an offset.
            kickoff = time.replace(tzinfo=time.tzinfo or timezone.utc).isoformat()
        except ValueError:
            pass
    return RoundEntry(id=e.idEvent, league=league,
        season=e.strSeason[:4] + '/' + e.strSeason[-2:], round=int(e.intRound),
        home=e.strHomeTeam, away=e.strAwayTeam, date=e.dateEvent,
        status=e.strStatus or '', source=source, kickoff=kickoff,
        homeGoals=goals(e.intHomeScore), awayGoals=goals(e.intAwayScore), updatedAt=at.isoformat())


def confirmed_result(league, home, away, kickoff, entries):
    """A round label may survive rescheduling; a score must match the exact kickoff."""
    if not kickoff or not kickoff.tzinfo:
        return None
    year = kickoff.year if kickoff.month >= 7 else kickoff.year - 1
    matches = []
    for row in entries:
        if (row.league != league or not row.season.startswith(str(year))
                or canonical(row.home, league) != canonical(home, league)
                or canonical(row.away, league) != canonical(away, league)):
            continue
        try:
            time = datetime.fromisoformat(row.kickoff)
            observed = datetime.fromisoformat(row.updatedAt)
        except ValueError:
            continue
        if (time == kickoff and observed.tzinfo and observed > kickoff
                and row.status == 'FT' and row.source
                and row.homeGoals is not None and row.awayGoals is not None):
            matches.append(row)
    return matches[0] if len(matches) == 1 else None


def recover_daily_results(rows, entries):
    recovered = 0
    for index, row in enumerate(rows):
        if row.get('finished') or row.get('state') in {'cancelled', 'postponed', 'abandoned', 'suspended'}:
            continue
        try:
            kickoff = datetime.fromisoformat(row['kickoff'].replace('Z', '+00:00'))
            teams = row['teams']
            result = confirmed_result(row.get('league'), teams['home']['name'], teams['away']['name'], kickoff, entries)
        except (KeyError, TypeError, ValueError):
            continue
        if not result:
            continue
        rows[index] = {**row, 'finished': True, 'started': True, 'state': 'finished', 'status': '已完场',
            'clock': '', 'scoreScope': '90分钟含补时', 'scoreSource': result.source,
            'scoreUpdatedAt': result.updatedAt,
            'teams': {s: {**teams[s], 'goals': getattr(result, s + 'Goals')} for s in ('home', 'away')}}
        recovered += 1
    return recovered


def refresh(limit: int = 3) -> int:
    """Bounded cached background collection. The web reader performs no requests."""
    path = PUBLIC / 'football-rounds.json'
    saved = load(path)
    records = {r['id']: r for r in saved.get('records', [])}
    checked = saved.get('checked', {})
    at = datetime.now(timezone.utc)
    year = at.year if at.month >= 7 else at.year - 1
    season = f'{year}-{year + 1}'
    entries = read_entries(path)
    missing = set()
    searches, unresolved = [], set()
    daily = load(PUBLIC / 'daily-football.json').get('matches', [])
    for match in daily:
        league = match.get('league')
        kickoff = datetime.fromisoformat(match['kickoff'])
        if league not in IDS:
            continue
        teams = match['teams']
        info = round_info(league, teams['home']['name'], teams['away']['name'], kickoff, entries)
        if match.get('state') == 'scheduled' and at < kickoff <= at + timedelta(days=5):
            if not info[1]:
                missing.add(league)
        if at - timedelta(days=7) <= kickoff < at:
            if not info[1]:
                key = f'event:{league}:{match["id"]}'
                if not checked.get(key) or at - datetime.fromisoformat(checked[key]) >= timedelta(minutes=10):
                    title = '_vs_'.join(teams[s].get('originalName') or teams[s]['name'] for s in ('home', 'away'))
                    source = SEARCH + '?' + urlencode({'e': title, 'd': kickoff.astimezone(timezone.utc).date().isoformat()})
                    searches.append((key, league, source, match))
            elif not match.get('finished') and not confirmed_result(league, teams['home']['name'], teams['away']['name'], kickoff, entries):
                unresolved.add(info[2])
    anchors = {}
    for league in IDS:
        past = [r for r in records.values() if r['league'] == league and r['season'].startswith(str(year)) and r['date'] < at.date().isoformat()]
        # This only prioritizes source requests; a round is never assigned by inference.
        anchors[league] = max(past, key=lambda r: (r['date'], r['round']))['round'] + 1 if past else (5 if league == 'ucl' else 12)
    candidates = []
    for league in IDS:
        maximum = 8 if league == 'ucl' else 34 if league == 'bundesliga' else 38
        for number in range(1, maximum + 1):
            key = f'{league}:{season}:{number}'
            stamp = checked.get(key)
            recent = datetime.fromisoformat(stamp) if stamp else None
            peers = [r for r in records.values() if r['league'] == league and r['round'] == number and r['season'].startswith(str(year))]
            active = any(abs((datetime.fromisoformat(r['date']).date() - at.date()).days) <= 7 for r in peers)
            source = f'{BASE}?id={IDS[league]}&r={number}&s={season}'
            legacy_result = source in unresolved and any('homeGoals' not in r for r in peers)
            if recent and not legacy_result and at - recent < (timedelta(minutes=5) if active else timedelta(days=1)):
                continue
            priority = -1 if source in unresolved else 0 if league in missing and abs(number - anchors[league]) <= 1 else 1 if active else 2
            candidates.append((priority, recent.timestamp() if recent else 0, abs(number - anchors[league]), key, league, number))
    round_tasks = [(priority, (key, league, f'{BASE}?id={IDS[league]}&r={number}&s={season}', number, None))
                   for priority, _, _, key, league, number in sorted(candidates)]
    tasks = [task for priority, task in round_tasks if priority < 0]
    tasks += [(key, league, source, None, match) for key, league, source, match in sorted(searches)]
    tasks += [task for priority, task in round_tasks if priority >= 0]
    count, errors = 0, []
    for index, (key, league, source, number, match) in enumerate(tasks[:limit]):
        if index:
            sleep(2)
        try:
            raw = fetch_json(source)
            value = Response.model_validate({'events': raw.get('event') if match else raw.get('events')})
            for e in value.events or []:
                if e.idLeague != IDS[league] or e.strSeason != season or not e.intRound.isdigit() or not 1 <= int(e.intRound) <= (8 if league == 'ucl' else 38):
                    continue
                if number is not None and int(e.intRound) != number:
                    continue
                if match and (e.dateEvent != datetime.fromisoformat(match['kickoff']).astimezone(timezone.utc).date().isoformat()
                        or any(canonical(getattr(e, 'str' + s.title() + 'Team'), league) != canonical(match['teams'][s]['name'], league) for s in ('home', 'away'))):
                    continue
                entry = event_entry(e, league, at, source)
                records[e.idEvent] = entry.model_dump()
            count += 1
        except (OSError, ValueError, KeyError, TypeError) as error:
            errors.append({'key': key, 'error': type(error).__name__})
        checked[key] = at.isoformat()
        publish(path, {'updatedAt': at.isoformat(), 'records': list(records.values()), 'checked': checked, 'errors': errors})
    if errors and not count:
        raise OSError('Football rounds: sources unavailable; retained previous records')
    return count


def round_info(league: str, home: str, away: str, kickoff: datetime, entries: list[RoundEntry]) -> tuple[str, str, str, bool]:
    """Match both team identities and the fixture date before assigning a round."""
    year = kickoff.year if kickoff.month >= 7 else kickoff.year - 1
    pairs = [r for r in entries if r.league == league and r.season.startswith(str(year))
        and canonical(r.home, league) == canonical(home, league)
        and canonical(r.away, league) == canonical(away, league)
        and (league != 'ucl' or r.date >= str(year) + '-09-01')]
    candidates = [r for r in pairs if abs((datetime.fromisoformat(r.date).date() - kickoff.date()).days) <= 3]
    if not candidates and len(pairs) == 1:
        candidates = pairs
    if len(candidates) != 1:
        return '', '', '', False
    row = candidates[0]
    # Qualification rounds share SportsDB numbers; September-onward league-phase fixtures are kept apart.
    peers = [r for r in entries if (r.league, r.season, r.round) == (row.league, row.season, row.round)
             and (league != 'ucl' or r.date >= row.season[:4] + '-09-01')]
    expected = 18 if league == 'ucl' else 9 if league == 'bundesliga' else 10
    complete = len(peers) == expected and all(r.status in {'FT', 'AET', 'PEN', 'Cancelled', 'CANC'} for r in peers)
    label = f'联赛阶段第{row.round}轮' if league == 'ucl' else f'第{row.round}轮'
    return row.season, label, row.source, complete
