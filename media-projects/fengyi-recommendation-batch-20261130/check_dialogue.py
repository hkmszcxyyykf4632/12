"""Transcribe the actual full dialogue mixes; never play through computer speakers."""
from pathlib import Path
import json
import os
import subprocess
import numpy as np
from faster_whisper import WhisperModel

os.environ['HF_HUB_DISABLE_TELEMETRY'] = '1'
P = Path(__file__).resolve().parent
model = WhisperModel('small', device='cpu', compute_type='int8', cpu_threads=4,
                     download_root='D:/Codex-local-video-tools/fengyi-20261128/speech-models')
records = []
for episode in json.loads((P / 'batch.json').read_text('utf-8'))['episodes']:
    folder = P / episode['folder']
    raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', str(folder / 'dialogue-mix.wav'),
                                   '-f', 'f32le', '-ac', '1', '-ar', '16000', 'pipe:1'])
    segments, info = model.transcribe(np.frombuffer(raw, dtype=np.float32), language='zh',
                                      beam_size=5, vad_filter=True, condition_on_previous_text=False)
    record = {'event': episode['event'], 'segments': [{'start': s.start, 'end': s.end, 'text': s.text} for s in segments],
              'expected': [line['text'] for line in json.loads((folder / 'script.json').read_text('utf-8'))['lines']]}
    records.append(record)
    print(episode['event'], ''.join(s['text'] for s in record['segments']), flush=True)
    (P / 'dialogue-speech-check.json').write_text(json.dumps({
        'method': 'faster-whisper small automatic transcription; not human listening or a naturalness assessment',
        'entries': records}, ensure_ascii=False, indent=2), encoding='utf-8')
print('DIALOGUE_CHECK_COMPLETE', flush=True)
