from pathlib import Path
import subprocess,json,time,os,shutil
root=Path(__file__).resolve().parent
python=root/'local'/'venv'/'Scripts'/'python.exe'
status=root/'work'/'local-install-status.json'
def report(state,**kw):
 d={'state':state,'updated_at':time.time(),**kw}
 status.write_text(json.dumps(d,indent=2),encoding='utf8');print(json.dumps(d),flush=True)
try:
 uv=shutil.which('uv') or str(Path(os.environ['USERPROFILE'])/'.local'/'bin'/'uv.exe')
 report('installing_cpu_engine')
 subprocess.run([uv,'pip','install','--python',str(python),'torch==2.7.1+cpu','torchaudio==2.7.1+cpu','--index-url','https://download.pytorch.org/whl/cpu'],check=True,timeout=1800)
 report('installing_audio_dependencies')
 requirements=['transformers>=4.51.0,<4.58.0','diffusers>=0.37.0','gradio==6.2.0','scipy','soundfile','loguru','einops','accelerate','diskcache','numba','vector-quantize-pytorch','toml','peft','lycoris-lora','modelscope','pytorch-wavelets','pywavelets','setuptools<72','librosa','matplotlib']
 subprocess.run([uv,'pip','install','--python',str(python),*requirements],check=True,timeout=1800)
 report('complete')
except Exception as e:
 report('failed',error=str(e));raise
