from pathlib import Path
import os, json, sys, time, subprocess
import numpy as np
os.environ['HF_HUB_DISABLE_IMPLICIT_TOKEN']='1'
from faster_whisper import WhisperModel
root=Path(__file__).resolve().parent
source=Path(sys.argv[1]) if len(sys.argv)>1 else root/'input/source-preview.m4a'
name=sys.argv[2] if len(sys.argv)>2 else 'source-preview'
status=root/'work'/f'{name}-asr-status.json'
status.write_text(json.dumps({'state':'loading','started':time.time()}),encoding='utf-8')
try:
 model=WhisperModel(os.environ.get('ASR_MODEL','base'),device='cpu',compute_type='int8',cpu_threads=6,download_root=str(root/'local/asr-models'))
 ffmpeg=Path('C:/Users/acer/AppData/Local/Microsoft/WinGet/Packages/Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe/ffmpeg-9.0.2-full_build/bin/ffmpeg.exe')
 raw=subprocess.check_output([str(ffmpeg),'-hide_banner','-loglevel','error','-i',str(source),'-ar','16000','-ac','1','-f','f32le','-'])
 samples=np.frombuffer(raw,dtype=np.float32)
 segments,info=model.transcribe(samples,language='zh',beam_size=5,vad_filter=False,condition_on_previous_text=False,no_speech_threshold=None)
 result={'language':info.language,'duration':info.duration,'segments':[{'start':s.start,'end':s.end,'text':s.text,'no_speech_prob':s.no_speech_prob,'avg_logprob':s.avg_logprob} for s in segments]}
 (root/'work'/f'{name}-asr.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
 status.write_text(json.dumps({'state':'completed','ended':time.time()}),encoding='utf-8')
except Exception as e:
 status.write_text(json.dumps({'state':'failed','error':str(e)}),encoding='utf-8')
 raise
