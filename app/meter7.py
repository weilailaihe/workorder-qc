"""Opt-in, durable reservation ledger. Stores usage only, never prompts or credentials."""
import datetime as dt,json,os,sqlite3,time,threading,uuid
import requests
from gateways import MAIN,community,current,access
from flow5 import Stop,decode,MODELS5
from reading import RATES

def connect(path):
    db=sqlite3.connect(path,timeout=20)
    db.execute('CREATE TABLE IF NOT EXISTS meter(id TEXT PRIMARY KEY,grp TEXT,task TEXT,amount REAL,info TEXT)')
    return db

class Meter:
    def __init__(self,path,cap,limits):
        self.path=path
        self.cap=cap
        self.limits=limits
        self.pause=threading.Event()
        self.lock=threading.Lock()
        self.next={}
        connect(path).close()
    def schedule(self,model,delay=0):
        # One reservation clock per model, including other processes using this ledger.
        while not self.pause.is_set():
            db=connect(self.path)
            try:
                with db:
                    db.execute('BEGIN IMMEDIATE')
                    db.execute('CREATE TABLE IF NOT EXISTS slots(model TEXT PRIMARY KEY,t REAL)')
                    row=db.execute('SELECT t FROM slots WHERE model=?',(model,)).fetchone()
                    now=time.time()
                    left=(row[0] if row else 0)-now
                    if delay or left<=0:
                        db.execute('INSERT OR REPLACE INTO slots VALUES(?,?)',(model,now+max(left,delay or (2.25 if model=="Q" else 1.45))))
                        return
            finally:db.close()
            self.pause.wait(min(left,5))
        raise Stop('已暂停')
    def reserve(self,uid,task,group,hold,info):
        db=connect(self.path)
        try:
            with db:
                db.execute('BEGIN IMMEDIATE')
                allused,subtotal=db.execute('SELECT coalesce(sum(amount),0),coalesce(sum(case when grp=? then amount end),0) FROM meter',(group,)).fetchone()
                if allused+hold>self.cap or subtotal+hold>self.limits[group]:
                    raise Stop('预算预留不足')
                db.execute('INSERT INTO meter VALUES(?,?,?,?,?)',(uid,group,task,hold,json.dumps(info)))
        finally:db.close()
    def call(self,task,group,m,prompt,limit=720,image=None):
        url=os.environ.get('OPC_URL',MAIN)
        if self.pause.is_set() or m not in ('D','Q') or os.getenv('QC_ALLOW_AI')!='1' or (url!=MAIN and not community()) or not access():
            raise Stop('未启用或已暂停')
        if not 0<limit<=1600 or len(prompt.encode())>28000:raise Stop('请求过长')
        model=MODELS5[m] if url==MAIN else os.environ['QC_MODEL_'+m]
        a,b=RATES[m] if url==MAIN else (float(os.environ['QC_IN_'+m]),float(os.environ['QC_OUT_'+m]))
        if not all(0<v<=500 for v in [a,b]):raise Stop('需有效单价')
        hold=(a*(len(prompt.encode())+512+(8192 if image else 0))+b*limit)*1.18e-6
        content=prompt if not image else [dict(type='text',text=prompt),dict(type='image_url',image_url={'url':image})]
        body=dict(model=model,messages=[dict(role='user',content=content)],temperature=0,max_tokens=limit)
        if url==MAIN:
            if m=='D':body['thinking']={'type':'disabled'}
            else:body['enable_thinking']=False
        for attempt in range(3):
            self.schedule(m)
            uid=uuid.uuid4().hex
            info=dict(model=model,route=current(),at=dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'),attempt=attempt+1)
            self.reserve(uid,task,group,hold,info)
            t=time.monotonic()
            charge=hold
            try:
                r=requests.post(url,json=body,headers={'Authorization':'Bearer '+access()},allow_redirects=False,timeout=(8,80))
                info['http']=r.status_code
                if r.status_code==429:
                    charge=0
                    self.schedule(m,12*(2**attempt))
                    if attempt<2: continue
                if r.status_code in (401,402,403): self.pause.set()
                if r.status_code!=200:raise Stop('网关响应 '+str(r.status_code))
                data=r.json()
                u=data['usage']
                x,y=u['prompt_tokens'],u['completion_tokens']
                if x<=0 or y<0 or x+y!=u['total_tokens']:raise Stop('账单格式异常')
                charge=(a*x+b*y)*1e-6
                info.update(tokens=x+y,usage=[x,y],tail=str(data.get('id',''))[-6:],yuan=round(charge,8))
                if charge>hold:self.pause.set()
                if data['choices'][0]['finish_reason']!='stop':raise Stop('截断')
                obj=decode(data['choices'][0]['message']['content'])
                if not isinstance(obj,dict) or access() in str(obj):raise Stop('返回异常')
                info['ok']=True
                return obj,info
            except Exception as e:
                info['error']=type(e).__name__
                raise
            finally:
                info['ms']=round(1000*(time.monotonic()-t))
                db=connect(self.path)
                with db:db.execute('UPDATE meter SET amount=?,info=? WHERE id=?',(charge,json.dumps(info),uid))
                db.close()
