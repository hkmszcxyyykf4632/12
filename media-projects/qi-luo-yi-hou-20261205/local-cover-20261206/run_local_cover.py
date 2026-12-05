from pathlib import Path
import os, sys, json, time, traceback, argparse
root=Path(__file__).resolve().parent
repo=root/'local/ACE-Step-1.5'
os.environ.update({'HF_HUB_DISABLE_IMPLICIT_TOKEN':'1','HF_HUB_OFFLINE':'1','TRANSFORMERS_OFFLINE':'1','TOKENIZERS_PARALLELISM':'false','OMP_NUM_THREADS':'8','MKL_NUM_THREADS':'8','ACESTEP_GENERATION_TIMEOUT':'1800','ACESTEP_CHECKPOINTS_DIR':str(repo/'checkpoints')})
sys.path.insert(0,str(repo))
parser=argparse.ArgumentParser()
parser.add_argument('--lyrics',default='work/sample-lyrics-v3.txt')
parser.add_argument('--strength',type=float,default=0.72)
parser.add_argument('--seed',type=int,default=20261206)
parser.add_argument('--name',default='female-cover-v3')
parser.add_argument('--bpm',type=int,default=96)
parser.add_argument('--flow-edit',action='store_true')
parser.add_argument('--shift',type=float,default=3.0)
args=parser.parse_args()
status=root/'work'/f'{args.name}-status.json'
started=time.time()
def update(state,**kw):
 d={'state':state,'started':started,'updated':time.time(),**kw}
 status.write_text(json.dumps(d,ensure_ascii=False,indent=2,default=str),encoding='utf-8')
 print(json.dumps(d,ensure_ascii=False,default=str),flush=True)
def progress(value,desc=None,**kw):
 update('generating',progress=value,description=desc)
try:
 update('loading_modules')
 import torch
 torch.set_num_threads(8)
 torch.set_num_interop_threads(2)
 from acestep import model_downloader
 # The cover path uses source audio directly. Its language-planner checkpoint is not needed.
 model_downloader.MAIN_MODEL_COMPONENTS=['acestep-v15-turbo','vae','Qwen3-Embedding-0.6B']
 from acestep.handler import AceStepHandler
 from acestep.inference import GenerationParams,GenerationConfig,generate_music
 update('loading_model')
 handler=AceStepHandler()
 message,ok=handler.initialize_service(str(repo),'acestep-v15-turbo',device='cpu',use_flash_attention=False,compile_model=False,offload_to_cpu=False,offload_dit_to_cpu=False,quantization=None,use_mlx_dit=False)
 if not ok: raise RuntimeError(message)
 update('model_loaded',message=message)
 params=GenerationParams(task_type='cover',instruction=handler.generate_instruction('cover'),src_audio=str(root/'input/source-preview.wav'),caption='Cantonese Cantopop ballad. Solo female lead vocal, warm clear alto, natural fluent Hong Kong Cantonese singing, smooth connected phrasing, gentle expressive vibrato. Piano, strings, soft acoustic drums. Same melody and tempo as the source audio, with the provided new lyrics.',lyrics=(root/args.lyrics).read_text(encoding='utf-8'),vocal_language='yue',bpm=args.bpm,timesignature='4',duration=30,inference_steps=8,shift=args.shift,dcw_enabled=False,seed=args.seed,thinking=False,use_cot_metas=False,use_cot_caption=False,use_cot_language=False,audio_cover_strength=args.strength,fade_in_duration=0.12,fade_out_duration=0.5)
 if args.flow_edit:
  params.task_type='text2music'
  params.instruction=handler.generate_instruction('text2music')
  params.flow_edit_morph=True
  params.flow_edit_source_caption='Cantonese pop ballad, solo adult male lead vocal, smooth legato phrasing, expressive vibrato, piano, strings and soft drums.'
  params.flow_edit_source_lyrics=(root/'input/source-lyrics-private.txt').read_text(encoding='utf-8')
  params.caption='Cantonese pop ballad, solo adult female lead vocal, smooth legato phrasing, expressive vibrato, piano, strings and soft drums.'
  params.shift=3.0
  params.dcw_enabled=False
 config=GenerationConfig(batch_size=1,use_random_seed=False,seeds=[args.seed],audio_format='flac')
 (root/'work'/f'{args.name}-request.json').write_text(json.dumps({'params':params.to_dict(),'config':config.to_dict()},ensure_ascii=False,indent=2),encoding='utf-8')
 result=generate_music(handler,None,params,config,save_dir=str(root/'results'/args.name),progress=progress)
 (root/'work'/f'{args.name}-result.json').write_text(json.dumps({'success':result.success,'status':result.status_message,'error':result.error,'audios':result.audios},ensure_ascii=False,indent=2,default=str),encoding='utf-8')
 if not result.success: raise RuntimeError(result.error or result.status_message)
 paths=[a.get('path') for a in result.audios]
 update('completed',elapsed=time.time()-started,paths=paths)
except Exception as e:
 update('failed',error=str(e),elapsed=time.time()-started)
 traceback.print_exc()
 sys.exit(1)
