"""Loopback-only standalone demo. Default fully offline. A separate, explicit opt-in is needed for a new model call."""
from protocol import *
from criterion import checklist,objection,decode
from guard import examine,unpack
from verdict import judge,challenge,bind,oppose
import sys,os,time,urllib.request,urllib.error,sqlite3,contextlib,argparse,secrets,threading
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlparse,unquote
from mimetypes import guess_type
SKU='hackathon/DeepSeek-V4.1-Flash-1214'
ROOT='https://opencsg.com/aigateway/v1/'
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*a,**kw):return None
def official(endpoint,body=None):
    if endpoint not in ('models','chat/completions'):raise ValueError('endpoint')
    key=os.environ['OPC_KEY']
    raw=None if not body else compact(body).encode()
    if raw and (key.encode()in raw or body.get('model')!=SKU):raise ValueError('scope')
    req=urllib.request.Request(ROOT+endpoint,data=raw,headers={'Authorization':'Bearer '+key,'Content-Type':'application/json'})
    with urllib.request.build_opener(NoRedirect).open(req,timeout=20) as r:
        return json.loads(r.read(1000000))
def price_check():
    models=official('models')['data']
    if [x['id'] for x in models]!=[SKU]:raise RuntimeError('需使用仅限黑客松模型的独立凭据')
    for side,cap in [('input',1.1),('output',4.4)]:
        q=models[0]['metadata']['pricing'][side+'_token_price']
        if q['currency']!='CNY' or not 0<q['price_per_million']<=cap:raise RuntimeError('费率异常')
class Client:
    def __init__(self,budget,folder):
        if not 0<budget<=1 or not os.environ.get('OPC_KEY'):raise RuntimeError('请设置专用 OPC_KEY，并显式指定本地演示额度 (0,1]')
        self.cap=budget
        folder.mkdir(parents=True,exist_ok=True)
        self.db=folder/'calls23.sqlite'
        with contextlib.closing(sqlite3.connect(self.db))as c,c:c.execute('create table if not exists jobs(k text primary key,hold real,answer text,receipt text)')
    def __call__(self,prompt):
        key=hashdata([SKU,prompt])
        limit=210;hold=((len(prompt.encode())+1024)*1.1+limit*4.4)*1.2e-6
        with contextlib.closing(sqlite3.connect(self.db)) as c,c:
            c.execute('begin immediate')
            r=c.execute('select answer,receipt from jobs where k=?',(key,)).fetchone()
            if r:
                if not r[0]:raise RuntimeError('请求状态不明，禁止重发')
                return json.loads(r[0]),dict(json.loads(r[1]),cache=True)
            if c.execute('select coalesce(sum(hold),0) from jobs').fetchone()[0]+hold>self.cap:raise RuntimeError('本地预算不足')
            price_check()
            c.execute('insert into jobs values(?,?,null,null)',(key,hold))
        start=time.monotonic()
        r=official('chat/completions',dict(model=SKU,messages=[dict(role='user',content=prompt)],temperature=0,max_tokens=limit,thinking=dict(type='disabled')))
        if r['model']not in [SKU,SKU.split('/')[1]] or r['choices'][0]['finish_reason']!='stop':raise ValueError('incomplete')
        u=r['usage'];a=u['prompt_tokens'];b=u['completion_tokens']
        if not 0<a<=len(prompt.encode())+1024 or not 0<b<=limit:raise ValueError('usage')
        cache=min(a,max(0,(u.get('prompt_tokens_details') or {}).get('cached_tokens') or 0))
        data=array(r['choices'][0]['message']['content'],1)[0]
        rec=dict(code='ok',tail=str(r['id'])[-6:],seconds=round(time.monotonic()-start,3),input=a,output=b,cached=cache,fee=((a-cache)*1.1+cache*.02+b*4.4)*1e-6,cache=False,digest=key)
        if not data or os.environ['OPC_KEY'] in compact([data,rec]):raise ValueError('unusable')
        with contextlib.closing(sqlite3.connect(self.db))as c,c:
            c.execute('update jobs set answer=?,receipt=? where k=?',(compact(data),compact(rec),key))
        return data,rec
def review(packet,ask):
    text=packet.get('text');kind=packet.get('kind')
    if not isinstance(text,str)or not 3<=len(text)<=600 or type(kind)!=int or kind not in range(4)or re.search(r'(?i)https?://|@|bearer\s|sk-[a-z0-9]|[0-9]{10,}',text):raise ValueError('text')
    request=[[TASKS[kind],text]]
    if packet.get('method')=='guard':
        value,b=ask(judge(request))
        res=bind(value,kind,text)
        if not res:raise ValueError('invalid result')
        calls=[b];second=None
        if value=='齐' and packet.get('counter'):
            raw,c=ask(examine(request));calls.append(c)
            second=unpack(raw,text)
            if not second:raise ValueError('unverified quote')
        return dict(guard=True,statement=True,claim=res,review=second,receipts=calls,model=SKU,approved=False)
    if packet.get('method')=='statement':
        value,b=ask(judge(request))
        res=bind(value,kind,text)
        if not res:raise ValueError('invalid result')
        calls=[b];ref=None
        if res[0]=='齐'and (packet.get('counter')or packet.get('local')!='齐'):
            r,c=ask(challenge(request));calls.append(c)
            ref=oppose(r,text)
        return dict(statement=True,claim=res,ref=ref,receipts=calls,model=SKU,approved=False)
    raw,b=ask(checklist(request))
    res=decode(raw)
    if not isinstance(res,list)or len(res)!=4 or res[0]not in ['齐','缺','查']or not isinstance(res[1],str)or not 2<=len(res[1])<=600 or res[1]not in text or not isinstance(res[2],str)or len(res[2])>65:raise ValueError('invalid quote')
    calls=[b];ref=None
    if res[0]=='齐'and (packet.get('counter')or packet.get('local')!='齐'):
        ref,b2=ask(objection(request));calls.append(b2)
        if not isinstance(ref,list)or len(ref)!=2 or ref[0]not in ['无反证','有反证']or not isinstance(ref[1],str)or ref[1]not in text:ref=None
    return dict(checklist=True,claim=res,ref=ref,receipts=calls,model=SKU,approved=False)
def serve(root,ask=None,port=5210):
    root=Path(root).resolve();host='127.0.0.1:'+str(port)
    lock=threading.Lock();nonce=secrets.token_hex(20)
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*a):pass
        def emit(self,code,payload,mime='application/json'):
            if not isinstance(payload,bytes):payload=compact(payload).encode()
            self.send_response(code)
            self.send_header('Content-Type',mime+'; charset=utf-8')
            self.send_header('X-Content-Type-Options','nosniff')
            self.send_header('X-Frame-Options','DENY')
            self.send_header('Cache-Control','no-store')
            self.send_header('Content-Length',str(len(payload)))
            self.end_headers();self.wfile.write(payload)
        def do_GET(self):
            if self.headers.get('Host')!=host:return self.emit(403,{})
            p=unquote(urlparse(self.path).path)
            if p=='/api/session':return self.emit(200,dict(enabled=bool(ask),token=nonce))
            f=(root/(p[1:] or 'index.html')).resolve()
            if not f.is_relative_to(root)or not f.is_file()or f.suffix.lower()not in ('.html','.css','.js','.json','.svg','.txt','.md','.csv','.mp4','.pptx','.zip','.pdf','.xlsx','.srt') or any(part.startswith('.')or part=='private'for part in f.relative_to(root).parts):return self.emit(404,{})
            self.emit(200,f.read_bytes(),guess_type(str(f))[0]or'application/octet-stream')
        def do_POST(self):
            if not ask or self.path!='/api/review' or self.headers.get('Origin')!='http://'+host or self.headers.get('Host')!=host or self.headers.get('X-Session')!=nonce:return self.emit(403,{})
            if not lock.acquire(False):return self.emit(429,{})
            try:
                n=int(self.headers.get('Content-Length','0'))
                if not 0<n<8000:raise ValueError()
                result=review(json.loads(self.rfile.read(n)),ask)
            except Exception:return self.emit(422,dict(message='未取得完整且可核实的回执。保留离线结果，禁止自动重发。'))
            finally:lock.release()
            self.emit(200,result)
    print('http://'+host+'/',flush=True)
    ThreadingHTTPServer(('127.0.0.1',port),Handler).serve_forever()
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--live-budget',type=float,default=0)
    p.add_argument('--port',type=int,default=5230)
    args=p.parse_args()
    ask=Client(args.live_budget,Path.home()/'.workorder-qc')if args.live_budget else None
    serve(H/'web' if (H/'web/index.html').exists() else H.parent/'docs/v23',ask,args.port)
