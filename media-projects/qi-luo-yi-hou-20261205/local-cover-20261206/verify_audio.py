from pathlib import Path
import json,sys,hashlib
import numpy as np
import soundfile as sf
path=Path(sys.argv[1]).resolve()
a,sr=sf.read(path,dtype='float32',always_2d=True)
frame=max(1,int(sr*.1))
complete=a[:len(a)//frame*frame].reshape(-1,frame,a.shape[1])
rms=np.sqrt(np.mean(complete.astype(np.float64)**2,axis=(1,2)))
result={'file':path.name,'duration_seconds':len(a)/sr,'sample_rate':sr,'channels':a.shape[1],'finite_samples':bool(np.isfinite(a).all()),'peak_dbfs':float(20*np.log10(max(1e-12,float(np.abs(a).max())))),'rms_dbfs':float(20*np.log10(max(1e-12,float(np.sqrt(np.mean(a.astype(np.float64)**2)))))),'silent_100ms_fraction':float(np.mean(rms<1e-4)),'clipped_sample_fraction':float(np.mean(np.abs(a)>=.9999)),'sha256':hashlib.file_digest(path.open('rb'),'sha256').hexdigest(),'perceptual_listening_performed':False,'note':'Signal checks only; lyric pronunciation and melody require separate review.'}
out=Path(sys.argv[2]) if len(sys.argv)>2 else path.with_suffix('.verification.json')
out.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(result,ensure_ascii=False))
assert result['finite_samples'] and result['duration_seconds']>25 and result['silent_100ms_fraction']<.4
