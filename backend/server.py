"""Loopback-only static replay service. No arbitrary paths, code execution or cloud dependencies."""
import argparse,gzip,http.server,json,mimetypes,pathlib,re,sys,urllib.parse
from common import *
TEAM={'Team_Nominal':'live_camera_success_002','Team_Withdrawal_Failure':'live_camera_withdrawal_failure_004'}
class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self,fmt,*args):print(self.log_date_time_string(),fmt%args,flush=True)
    def do_HEAD(self):self.handle_get(head=True)
    def do_GET(self):self.handle_get()
    def handle_get(self,head=False):
        path=urllib.parse.unquote(urllib.parse.urlsplit(self.path).path)
        if path=='/health':return self.send_json(dict(app=CONFIG['name'],version='1.1.0',status='ok',pid=__import__('os').getpid()),head)
        if path=='/api/catalog':return self.file(ROOT/'datasets/catalog.json',head)
        match=re.fullmatch(r'/api/experiment/([A-Za-z0-9_-]+)/(manifest|summary)',path)
        if match:return self.file(ROOT/'datasets'/match[1]/(match[2]+'.json'),head)
        match=re.fullmatch(r'/media/(Team_Nominal|Team_Withdrawal_Failure)/(reset_0(?:_wrist)?\.mp4)',path)
        if match:return self.file(REPO/'play2perfect/docs/week6/evidence'/TEAM[match[1]]/match[2],head)
        mappings={'/models/':ROOT/'models','/datasets/':ROOT/'datasets','/report-figures/':REVIEW/'figures','/reports/':ROOT/'reports'}
        for prefix,folder in mappings.items():
            if path.startswith(prefix):
                candidate=(folder/path[len(prefix):]).resolve()
                if not candidate.is_relative_to(folder.resolve()):return self.send_error(403)
                return self.file(candidate,head)
        if path=='/':path='/index.html'
        base=ROOT/'frontend';candidate=(base/path.lstrip('/')).resolve()
        if not candidate.is_relative_to(base.resolve()):return self.send_error(403)
        return self.file(candidate,head)
    def send_json(self,obj,head):
        raw=json.dumps(obj).encode();self.send_response(200);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(raw)));self.end_headers()
        if not head:self.wfile.write(raw)
    def file(self,path,head=False):
        if not path.is_file() or path.suffix.lower() not in ('.json','.js','.css','.html','.png','.svg','.pdf','.csv','.glb','.mp4','.txt'):return self.send_error(404)
        size=path.stat().st_size;mime=mimetypes.guess_type(str(path))[0] or 'application/octet-stream'
        if path.suffix=='.js':mime='text/javascript'
        offset=0;end=size-1;partial=False
        match=re.fullmatch(r'bytes=(\d+)-(\d*)',self.headers.get('Range',''))
        if match:
            offset=int(match[1]);end=min(int(match[2]) if match[2] else end,end);partial=True
            if offset>end:return self.send_error(416)
        raw=None;compressed=False
        if not partial and path.suffix=='.json' and size>100000 and 'gzip' in self.headers.get('Accept-Encoding',''):
            cache=getattr(self.server,'gzip_cache',None)
            if cache is None:cache=self.server.gzip_cache={}
            key=(str(path),path.stat().st_mtime_ns)
            if key not in cache:cache[key]=gzip.compress(path.read_bytes(),compresslevel=1)
            raw=cache[key];compressed=True
        self.send_response(206 if partial else 200);self.send_header('Content-Type',mime)
        self.send_header('Content-Length',str(len(raw) if compressed else end-offset+1));self.send_header('Accept-Ranges','bytes');self.send_header('Cache-Control','no-cache')
        if compressed:self.send_header('Content-Encoding','gzip');self.send_header('Vary','Accept-Encoding')
        if partial:self.send_header('Content-Range',f'bytes {offset}-{end}/{size}')
        self.end_headers()
        if head:return
        try:
            if raw is not None:self.wfile.write(raw)
            else:
                with path.open('rb') as f:
                    f.seek(offset);remaining=end-offset+1
                    while remaining>0:
                        block=f.read(min(262144,remaining));self.wfile.write(block);remaining-=len(block)
        except (BrokenPipeError,ConnectionResetError,ConnectionAbortedError):pass
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--port',type=int,default=7866);a=p.parse_args()
    server=http.server.ThreadingHTTPServer(('127.0.0.1',a.port),Handler)
    print(f'{CONFIG["name"]} 1.1.0 http://127.0.0.1:{a.port}',flush=True);server.serve_forever()
