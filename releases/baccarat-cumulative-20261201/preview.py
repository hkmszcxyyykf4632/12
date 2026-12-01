from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2] / 'footballknow' / 'public'
HEAD = "<!doctype html><html lang='zh-CN'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><link rel='stylesheet' href='/styles.css'><link rel='stylesheet' href='/baccarat.css'><title>累计盈亏检查</title></head><body><main id='main' style='margin:0 auto;padding:16px;max-width:1200px'></main><script type='module'>"
FIXTURE = """
import {createDeck,DEFAULT_RATES,STORAGE_KEY} from '/baccarat-core.mjs';
import {restoreStudySession} from '/baccarat-study.mjs';
import {ensureReplay,queueReplayBet,revealReplay} from '/baccarat-replay.mjs';
import {CUMULATIVE_KEY} from '/baccarat-cumulative.mjs';
const shoes=[];
for(let i=0;i<7;i++){
 const s=restoreStudySession(JSON.stringify({version:1,id:'qa-'+i,createdAt:'2026-12-01T00:00:00Z',deck:createDeck(),revealed:0,rounds:[],pending:[],rates:{...DEFAULT_RATES}}));ensureReplay(s);
 queueReplayBet(s,{type:i%2?'B':'P',stake:10000});revealReplay(s);
 queueReplayBet(s,{type:'B',stake:10000});revealReplay(s);revealReplay(s,true);shoes.push(s);
}
localStorage.removeItem(CUMULATIVE_KEY);
localStorage.setItem(STORAGE_KEY,JSON.stringify(shoes[6]));
localStorage.setItem(STORAGE_KEY+'.archive',JSON.stringify(shoes.slice(0,6)));
history.replaceState(null,'','/');
"""
class Handler(SimpleHTTPRequestHandler):
 def __init__(self,*args,**kw): super().__init__(*args,directory=str(ROOT),**kw)
 def do_GET(self):
  if self.path in ['/', '/seven-shoes']:
   html=(HEAD+(FIXTURE if self.path=='/seven-shoes' else '')+"import {renderBaccarat} from '/baccarat-page.mjs';renderBaccarat();</script></body></html>").encode('utf-8')
   self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.send_header('Content-Length',str(len(html)));self.end_headers();self.wfile.write(html)
  else: super().do_GET()
ThreadingHTTPServer(('127.0.0.1',8789),Handler).serve_forever()
