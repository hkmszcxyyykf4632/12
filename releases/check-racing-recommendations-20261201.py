"""Read-only live audit, with sealed forecasts copied into an isolated temporary state."""
import concurrent.futures
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
from datetime import datetime, timezone
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'footballknow'))
from football import recommendation_candidates as candidates, racing_statistics


def get(number):
    ident = f'2026-12-02-HV-{number}'
    with urlopen('https://inwesting.shop/api/racing/races/' + ident, timeout=30) as response:
        race = json.load(response)
    with urlopen('https://inwesting.shop/api/racing/races/' + ident + '/analysis', timeout=30) as response:
        analysis = json.load(response)
    return race, analysis['reports']['pre']


with concurrent.futures.ThreadPoolExecutor(max_workers=3) as executor:
    data = list(executor.map(get, range(1, 10)))
with tempfile.TemporaryDirectory(prefix='fengyi-late-odds-audit-') as scratch:
    folder = Path(scratch); public = folder / 'public'; races = public / 'racing' / 'races'; races.mkdir(parents=True)
    candidates.STATE = racing_statistics.STATE = folder
    candidates.PUBLIC = public; racing_statistics.FOLDER = public / 'racing'
    with sqlite3.connect(folder / 'racing-analysis.sqlite3') as db:
        db.execute('CREATE TABLE reports(race_id TEXT, phase TEXT, issued_at TEXT, content TEXT)')
        for race, report in data:
            (races / (race['id'] + '.json')).write_text(json.dumps(race), encoding='utf8')
            db.execute('INSERT INTO reports VALUES(?,?,?,?)', (race['id'], 'pre', report['issuedAt'], json.dumps(report)))
    db.close()
    at = datetime.now(timezone.utc)
    choices = candidates.racing_candidates(at)
    result = {'checkedAt': at.isoformat(), 'liveMutation': False, 'candidates': [c.model_dump(mode='json') for c in sorted(choices, key=lambda c: -c.priority)],
        'races': [{'raceId': race['id'], 'originalIssuedAt': report['issuedAt'], 'originalHasWinQuotes': any(p['type']=='WIN' and p.get('quotes') for p in report.get('marketSnapshot',{}).get('pools',[])),
            'coverage': report.get('profileCoverage'), 'activeEntries': [{'id':h['id'],'number':h['number']} for h in race['entries'] if not h.get('withdrawn')], 'currentWinPool': next((p for p in race.get('pools',[]) if p['type']=='WIN'), None)} for race,report in data]}
    out = ROOT / 'releases/racing-selection-audit-20261201.json'
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n', encoding='utf8')
    print(json.dumps({'eligible': len(choices), 'selection': result['candidates'][:1]}, ensure_ascii=False))
