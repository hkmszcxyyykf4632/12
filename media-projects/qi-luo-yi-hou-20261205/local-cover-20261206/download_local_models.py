import os
os.environ['HF_HUB_DISABLE_IMPLICIT_TOKEN']='1'
from pathlib import Path
import json,time,hashlib,shutil
from huggingface_hub import snapshot_download
root=Path(__file__).resolve().parent
(root/'work').mkdir(exist_ok=True)
status=root/'work'/'local-model-download.json'
def write(state,**kw):
 data={'state':state,'time':time.time(),**kw}
 status.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
 print(json.dumps(data),flush=True)
try:
 write('downloading',expected_bytes=6336669174)
 folder=snapshot_download(repo_id='ACE-Step/Ace-Step1.5',revision='19671f406d603126926c1b7e2adc169acbcade22',local_dir=root/'local'/'ACE-Step-1.5'/'checkpoints',allow_patterns=['acestep-v15-turbo/*','vae/*','Qwen3-Embedding-0.6B/*'],token=False,max_workers=3)
 checkpoint=Path(folder).resolve()
 for relative in ['acestep-v15-turbo/model.safetensors','vae/diffusion_pytorch_model.safetensors','Qwen3-Embedding-0.6B/model.safetensors']:
  target=checkpoint/relative
  if not target.exists():
   cache=checkpoint/'.cache/huggingface/download'/Path(relative).parent
   metadata=(cache/(target.name+'.metadata')).read_text(encoding='utf-8').splitlines()
   expected=metadata[1]
   for candidate in cache.glob('*.incomplete'):
    if hashlib.file_digest(candidate.open('rb'),'sha256').hexdigest()==expected:
     assert target.resolve().is_relative_to(checkpoint)
     shutil.copyfile(candidate,target)
     break
  if not target.is_file() or target.stat().st_size<1000000:
   raise RuntimeError('Missing downloaded weights: '+relative)
 write('complete',folder=str(folder))
except Exception as e:
 write('failed',error=str(e))
 raise
