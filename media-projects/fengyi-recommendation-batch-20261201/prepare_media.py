from pathlib import Path
import subprocess,sys,json,datetime
p=Path(__file__).resolve().parent
for entry in ['generate_voices_batch.py','compose_batch.py','validate_batch.py','check_dialogue.py']:
    print('START',entry,flush=True)
    subprocess.run([sys.executable,str(p/entry)],check=True)
    print('DONE',entry,flush=True)
(p/'pre-render-complete.json').write_text(json.dumps({'complete':True,'at':datetime.datetime.now(datetime.timezone.utc).isoformat()}),encoding='utf8')
