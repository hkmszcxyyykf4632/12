import sys,json
from pathlib import Path
import librosa,numpy as np
p=Path(__file__).resolve().parent
result={}
for name,path in [('source',p/'input/source-preview.wav'),('v3b',p/'results/female-cover-v3b/98a69145-c5fb-5c10-05fb-5f850d4455d1.flac')]:
 y,sr=librosa.load(path,sr=22050)
 tempo,beats=librosa.beat.beat_track(y=y,sr=sr,trim=False)
 result[name]={'estimated_bpm':float(np.asarray(tempo).reshape(-1)[0]),'beats':len(beats)}
(p/'work/tempo-check.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
print(result)
