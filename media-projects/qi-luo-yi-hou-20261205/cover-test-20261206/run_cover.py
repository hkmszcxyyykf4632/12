import json
import sys
import time
from pathlib import Path

from gradio_client import Client, handle_file

ROOT = Path(__file__).resolve().parent
STATUS = ROOT / 'work' / 'generation-status.json'


def record(state, **extra):
    payload = {'state': state, 'updated_at': time.time(), **extra}
    STATUS.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(payload, ensure_ascii=False), flush=True)


lyrics = '''[Chorus]
當歡呼遠走 最暖是平淡
走過高低 起落也心安
摔痛後 才懂身邊那雙手
能載著疲倦過寒流
幾次輸 也不必抹掉半生
路途上 讓我仍善良'''

caption = (
    'Cantonese Cantopop ballad, solo warm expressive female alto singing in native '
    'Hong Kong Cantonese, legato melodic phrasing, natural breath and restrained vibrato, '
    'intimate emotional singing, piano and soft strings, acoustic drums and bass. '
    'Keep the source song melodic contour, tempo, harmony and phrase timing. '
    'Sing only the supplied new Cantonese lyrics. No spoken narration, no male lead, '
    'no rap, no scat, no English words.'
)

try:
    info = json.loads((ROOT / 'work' / 'ace-api-info.json').read_text(encoding='utf-8'))
    endpoint = info['named_endpoints']['/generation_wrapper']
    params = {p['parameter_name']: p.get('parameter_default') for p in endpoint['parameters']}
    params.update({
        'selected_model': 'acestep-v15-xl-turbo',
        'generation_mode': 'cover',
        'simple_query_input': '',
        'simple_vocal_language': 'yue',
        'param_4': caption,
        'param_5': lyrics,
        'param_9': 'yue',
        'param_12': False,
        'param_13': '20261206',
        'param_15': 30,
        'param_16': 1,
        'param_18': '',
        'param_22': 0.7,
        'param_23': 'cover',
        'param_30': 'flac',
        'param_32': False,
        'param_37': False,
        'param_38': False,
        'param_39': False,
    })
    (ROOT / 'work' / 'cover-request.json').write_text(
        json.dumps(params, ensure_ascii=False, indent=2), encoding='utf-8'
    )
    (ROOT / 'work' / 'sample-lyrics.txt').write_text(lyrics, encoding='utf-8')
    record('connecting')
    client = Client('https://ace-music-ace-step-v1-5.hf.space', token=False,
                    download_files=ROOT / 'results', verbose=False, analytics_enabled=False)
    params['param_17'] = handle_file(str(ROOT / 'input' / 'source-preview.m4a'))
    job = client.submit(**params, api_name='/generation_wrapper')
    record('submitted')
    last_status = None
    while not job.done():
        detail = job.status()
        current = str(detail)
        if current != last_status:
            record('running', detail=current)
            last_status = current
        time.sleep(5)
    result = job.result()
    (ROOT / 'work' / 'generation-result.json').write_text(
        json.dumps(result, ensure_ascii=False, indent=2, default=str), encoding='utf-8'
    )
    record('complete', result_file=str(ROOT / 'work' / 'generation-result.json'))
except Exception as exc:
    record('failed', error=str(exc), error_type=type(exc).__name__)
    raise
