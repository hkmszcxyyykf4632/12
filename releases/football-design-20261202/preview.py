"""Local static preview with read-only, cached public data from the live site."""
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from urllib.request import urlopen, Request
from urllib.parse import urlsplit
from threading import Lock
import time
ROOT=Path(__file__).resolve().parents[2]/'footballknow'/'public'
CACHE={};LOCK=Lock()
class Handler(SimpleHTTPRequestHandler):
 def __init__(self,*args,**kwargs):super().__init__(*args,directory=str(ROOT),**kwargs)
 def do_GET(self):
  path=urlsplit(self.path).path
  if path.startswith('/api/') or path.endswith('.json'):
   if path.startswith('/api/admin') or '..' in path:
    self.send_error(403);return
   try:
    with LOCK:entry=CACHE.get(self.path)
    if not entry or time.time()-entry[0]>180:
     with urlopen(Request('https://inwesting.shop'+self.path,headers={'User-Agent':'Fengyi-Layout-Preview/1.0'}),timeout=45) as response:
      raw=response.read(20000000);entry=(time.time(),raw,response.headers.get('Content-Type','application/json'))
     with LOCK:CACHE[self.path]=entry
    self.send_response(200);self.send_header('Content-Type',entry[2]);self.send_header('Cache-Control','no-store');self.send_header('Content-Length',str(len(entry[1])));self.end_headers();self.wfile.write(entry[1])
   except Exception as error:self.send_error(502,type(error).__name__)
  else:super().do_GET()
 def end_headers(self):self.send_header('Cache-Control','no-store');super().end_headers()
 def do_POST(self):self.send_error(405,'Read-only preview')
 def do_PUT(self):self.send_error(405,'Read-only preview')
 def do_DELETE(self):self.send_error(405,'Read-only preview')
if __name__=='__main__':ThreadingHTTPServer(('127.0.0.1',8790),Handler).serve_forever()
