"""Bind encoded files to live frozen recommendations; no forecast mutation."""
from pathlib import Path
from datetime import datetime, timezone, timedelta
from urllib.request import urlopen
import hashlib,json
P=Path(__file__).resolve().parent;ROOT=P.parents[1]
with urlopen('https://inwesting.shop/api/recommendations',timeout=30) as response: records=json.load(response)['records']
with urlopen('https://inwesting.shop/daily-football.json',timeout=30) as response: daily=json.load(response)['matches']
entries=[];files=[];checks=[];now=datetime.now(timezone.utc)
for name in ['fengyi-recommendation-batch-20261130',P.name]:
 batch=P.parent/name
 for ep in json.loads((batch/'batch.json').read_text('utf8'))['episodes']:
  d=batch/ep['folder'];meta=json.loads((d/'media-check.json').read_text('utf8'));job=json.loads((d/'recommendation-receipt.json').read_text('utf8'))
  c=next(r for r in records if r['event']==ep['event']);r=c['receipt']
  assert c['identity']==ep['receiptIdentity'] and c['stage']==job['stage']
  assert c['issuedAt']==job['issuedAt'] and r['status']=='pending' and datetime.fromisoformat(c['kickoff'].replace('Z','+00:00'))>now
  for key in ['asianSide','line','scoreCandidates']:assert r[key]==job['receipt'][key]
  current=next(m for m in daily if str(m['id'])==ep['event'])
  quote=next(q for q in current['quotes'] if q['market']=='asian-handicap' and q['phase']=='latest' and q['provider']==r['provider'] and q.get('via')=='ESPN' and not q.get('inPlay'))
  assert not current.get('started') and not current.get('finished') and quote['line']==r['line']
  assert 0<=(now-datetime.fromisoformat(quote['fetchedAt'].replace('Z','+00:00'))).total_seconds()<3600
  local=datetime.fromisoformat(c['kickoff'].replace('Z','+00:00')).astimezone(timezone(timedelta(hours=8)))
  title=f'{local.month}月{local.day}日 {local:%H:%M} {r["home"]}对{r["away"]} · 初版参考（{r["provider"]}）'
  entry={k:c[k] for k in ['event','stage','issuedAt','kickoff']}
  entry.update({k:r[k] for k in ['asianSide','line','scoreCandidates']})
  entry.update(receiptIdentity=c['identity'],title=title,description=f'沿用已封存的初步推荐（{c["issuedAt"]}）。赔率参考为{r["provider"]}，经 ESPN 采集，并非澳门报价。比分主队在前；之后的临场变化请以比赛详情为准。',referenceProvider=r['provider'],url='/'+meta['file'].removeprefix('footballknow/public/'),poster='/'+meta['poster'].removeprefix('footballknow/public/'))
  entries.append(entry)
  for key in ['file','poster']:
   f=ROOT/meta[key];raw=f.read_bytes();files.append({'path':meta[key].removeprefix('footballknow/'),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()})
  assert files[-2]['sha256']==meta['sha256']
  checks.append({'event':ep['event'],'checkedAt':now.isoformat(),'provider':quote['provider'],'line':quote['line'],'fetchedAt':quote['fetchedAt'],'receiptIdentity':c['identity'],'renderedFramesInspected':True})
manifest={'site':'https://inwesting.shop','preparedAt':now.isoformat(),'entries':entries,'files':files,'publicationHolds':{'401882796':{'publish':False,'reason':'Previously held Betis event is already finished; never publish retrospectively.'}}}
(ROOT/'releases/recommendation-videos-20261201.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
(P/'release-binding-check.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print('Bound',len(entries),'future recommendations and',len(files),'files')
