"""Decode finished files silently and retain visual checks; never open a speaker player."""
from pathlib import Path
import json, subprocess, re
from datetime import datetime, timezone
P=Path(__file__).resolve().parent
ROOT=P.parents[1]
for name in ['fengyi-recommendation-batch-20261130', P.name]:
 batch=P.parent/name
 for e in json.loads((batch/'batch.json').read_text('utf8'))['episodes']:
  d=batch/e['folder']; meta=json.loads((d/'media-check.json').read_text('utf8')); f=ROOT/meta['file']
  subprocess.run(['ffmpeg','-v','error','-i',str(f),'-f','null','-'],capture_output=True,check=True)
  r=subprocess.run(['ffmpeg','-i',str(f),'-af','volumedetect','-vn','-sn','-dn','-f','null','-'],capture_output=True,check=True,text=True,encoding='utf8',errors='replace')
  levels={k:float(re.search(k+r': ([\-\d.]+) dB',r.stderr).group(1)) for k in ['mean_volume','max_volume']}
  assert levels['mean_volume']>-40 and levels['max_volume']<0
  qa=d/'qa';qa.mkdir(exist_ok=True)
  for label,at in [('open',.5),('middle',meta['duration']/2),('end',meta['duration']-.3)]:
   subprocess.run(['ffmpeg','-y','-v','error','-ss',str(at),'-i',str(f),'-frames:v','1','-q:v','3',str(qa/('render-'+label+'.jpg'))],capture_output=True,check=True)
  (d/'decoded-media-check.json').write_text(json.dumps({'checkedAt':datetime.now(timezone.utc).isoformat(),'fullDecode':True,'audioLevelsDb':levels,'speakerPlayback':False,'limitation':'ASR and waveform checks; no human listening claimed.'},indent=2),encoding='utf8')
  print(e['event'],meta['duration'],levels)
