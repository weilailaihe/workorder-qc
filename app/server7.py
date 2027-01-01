"""Local single-site service. Bind to loopback. Never publish this service as GitHub Pages."""
import os,sys,secrets,sqlite3,json,io,datetime as dt,time,uuid,math,threading
from pathlib import Path
from contextlib import closing
from flask import redirect,Flask,request,jsonify,send_from_directory,send_file,Response
from work7 import normalize,inspect_rows,pack,Stop,convert
from proof91 import decode_file
from trace92 import verify as verify91,reserve,retest
from work8 import pipeline,compare_source,parse_source
from team6 import parse_order
if os.getenv('QC14_RUNTIME'):
    from review14 import analyze
else:
    from review13 import analyze
from flow5 import text
from gateways import MAIN,access,current
from meter7 import Meter
from werkzeug.security import generate_password_hash,check_password_hash
from functools import wraps
from collections import defaultdict,deque
from openpyxl import Workbook

DOC=Path(__file__).resolve().parents[1]/'docs'
ROLE=['检验员','工艺工程师','质量主管']
PROFILES=['inspect','process','review']
STAGES={'签收':('待签收',1,'整改中'),'送审':('整改中',1,'待复核'),'退回':('待复核',2,'整改中'),'归档':('待复核',2,'已归档')}
def now():return dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')
def database(path):
    db=sqlite3.connect(path,timeout=8)
    db.row_factory=sqlite3.Row
    db.executescript('''CREATE TABLE IF NOT EXISTS orders(id TEXT PRIMARY KEY,rev INTEGER NOT NULL,data TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS history(id TEXT,rev INTEGER,data TEXT NOT NULL,PRIMARY KEY(id,rev));
    CREATE TABLE IF NOT EXISTS draft(id TEXT PRIMARY KEY,data TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS used(id TEXT PRIMARY KEY);
    CREATE TABLE IF NOT EXISTS audit8(id TEXT PRIMARY KEY,body TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS received(id TEXT PRIMARY KEY,body TEXT,ref TEXT);
    PRAGMA user_version=2;''')
    return db
def readings(rows,checks):
    if type(checks)!=list or len(checks)!=len(rows):raise ValueError('必须复测全部行')
    result=[]
    for i,((lo,hi,_),r) in enumerate(zip(rows,checks)):
        if not isinstance(r,dict):raise ValueError('缺复测')
        v=convert(r['value'],'mm')
        u=convert(r['u'],'um')
        ok=convert(lo,'mm')<v-u and v+u<convert(hi,'mm')
        result.append(dict(row=i+1,value=r['value'],u=r['u'],ok=ok))
    return result
def check_prior(db,source):
    if source.get('prior'):
        found=db.execute('SELECT data FROM orders WHERE id=?',(source['prior'],)).fetchone()
        if not found or json.loads(found[0])['state']!='已归档':raise Stop('仅可引用已归档工单')
def change(db,id,role,p):
    action=p['action']
    if action=='创建':
        if role!=0:raise PermissionError
        rows=normalize(p['rows'])
        source=parse_source(p)
        check_prior(db,source)
        conflicts=compare_source(rows,source)
        if conflicts:raise Stop('；'.join(conflicts))
        v=inspect_rows(rows)
        if all(r['code']=='N' for r in v):raise ValueError('无异常或边界测点')
        id='YC-'+uuid.uuid4().hex[:10].upper()
        due=dt.date.fromisoformat(p['due']).isoformat()
        obj=dict(id=id,rev=0,station=text(p['station'],32),issue=text(p['issue'],80),rows=rows,decision=v,
            state='待签收',assignee='process',due=due,created=now(),trail=[],checks=[],rounds=[],reviewer='review')
        if p.get('draftId'):
            if db.execute("SELECT 1 FROM used WHERE id=?",(p['draftId'],)).fetchone():raise Stop('本次模型记录已建单')
            db.execute("INSERT INTO used VALUES(?)",(p['draftId'],))
            d=db.execute('SELECT data FROM draft WHERE id=?',(p['draftId'],)).fetchone()
            if not d:raise ValueError('找不到模型记录')
            saved=json.loads(d[0])
            if saved['rows']!=rows or saved['station']!=obj['station'] or saved['note']!=obj['issue']:raise ValueError('原表或备注已改变，请重新分析')
            obj['ai']=saved
        message='指派工艺工程师，截止 '+due
        if 'ai' in obj:
            events=obj['ai']['events']
            if not any(e['step']=='confirmed' for e in events):raise Stop('该草稿缺少首检确认，请重新分析')
            basis=next(e for e in events if e['step']=='compute').get('source',{})
            if any(k in p for k in ('claim','gauge','reference','prior','maintenance','photoRef','serviceId')) and basis and source!=basis:
                raise Stop('对照资料已变更，请重新核查')
            source=basis or source
        if p.get('proof91') is not None:
            obj['proof91']=verify91(rows,p['proof91'])
        if 'ai' in obj and obj['ai'].get('proof91'):
            prev=obj['ai']['proof91']
            if 'proof91' in obj and any(obj['proof91'].get(k)!=prev.get(k) for k in ('sha256','part','serial','batch','drawing','root','lineage')):
                raise Stop('独立凭证已变化，请重审')
            obj['proof91']=prev
        if 'proof91' in obj:
            marker=obj['proof91']['sha256']
            if db.execute("SELECT 1 FROM orders WHERE json_extract(data,'$.proof91.sha256')=?",(marker,)).fetchone():raise Stop('量具记录已用于其他工单')
            reserve(db,obj['proof91'],id)
        obj['source']=source
    else:
        state,actor,target=STAGES[action]
        if actor!=role:raise PermissionError
        row=db.execute('SELECT data FROM orders WHERE id=?',(id,)).fetchone()
        if not row:raise ValueError('工单不存在')
        obj=json.loads(row[0])
        if obj['rev']!=p.get('rev') or obj['state']!=state:raise Stop('版本冲突或流程不允许，请刷新')
        message=text(p['comment'],400)
        if action=='送审':
            checks=readings(obj['rows'],p['checks'])
            record=text(p['record'],50)
            if any(z['record']==record for z in obj['rounds']):raise ValueError('复测记录号已用')
            if obj.get('proof91'):retest(obj['proof91'],obj['rounds'],record,p.get('gauge'),p.get('independent'))
            obj['rounds'].append(dict(record=record,gauge=text(p['gauge'],40),method=text(p['method'],140),checks=checks,at=now(),comment=message))
            if obj.get('proof91'):obj['rounds'][-1]['independent']=True
            obj['checks']=checks
        if action=='归档' and obj.get('proof91'):
            if not obj['rounds'] or not obj['rounds'][-1].get('independent'):raise Stop('缺少独立复测，只能退回')
            if p.get('confirmedOrigin') is not True:raise Stop('主管须复核原件来源后归档')
            obj['confirmedOrigin']=True
        if action=='归档' and (not obj['rounds'] or not all(c['ok'] for c in readings(obj['rows'],obj['checks']))):
            raise Stop('复测区间触限或证据不完整，只能退回')
        obj['state']=target
    obj['rev']+=1
    obj['updated']=now()
    obj['trail'].append(dict(rev=obj['rev'],action=action,actor=PROFILES[role],role=ROLE[role],at=obj['updated'],comment=message))
    args=(id,obj['rev'],pack(obj))
    db.execute('INSERT INTO history VALUES(?,?,?)',args)
    db.execute('INSERT OR REPLACE INTO orders VALUES(?,?,?)',args)
    return obj

def sheet(rows):
    wb=Workbook()
    s=wb.active;s.title='整改台账'
    s.append(['工单号','工位','异常','当前状态','到期','复测轮数','负责人','版本','建单时间','更新时间'])
    checks=wb.create_sheet('复测记录')
    checks.append(['工单号','记录号','量具','方法','行号','实测 mm','U μm','区间在限内'])
    log=wb.create_sheet('版本操作')
    log.append(['工单号','版本','动作','角色','时间','意见'])
    for o in rows:
        s.append([o[k] for k in ['id','station','issue','state','due']]+[len(o['rounds']),o['assignee'],o['rev'],o['created'],o['updated']])
        for r in o['rounds']:
            for c in r['checks']:checks.append([o['id'],r['record'],r['gauge'],r['method'],c['row'],c['value'],c['u'],str(c['ok'])])
        for e in o['trail']:log.append([o['id']]+[e[k] for k in ['rev','action','role','at','comment']])
    from openpyxl.utils import get_column_letter
    for ws in wb:
        ws.freeze_panes='A2'
        ws.auto_filter.ref=ws.dimensions
        for row in ws:
            for c in row:
                if isinstance(c.value,str):c.data_type='s'
                ws.column_dimensions[get_column_letter(c.column)].width=25
    b=io.BytesIO();wb.save(b);b.seek(0)
    return b

def create_app(folder,keys=None,test_meter=None):
    os.environ.setdefault('OPC_URL',MAIN)
    folder=Path(folder);folder.mkdir(exist_ok=True,parents=True)
    path=folder/'workflow.sqlite'
    with closing(database(path)):pass
    cap=float(os.environ.get('QC_CAP','0'))
    if not math.isfinite(cap) or not 0<=cap<=12:raise ValueError('预算须在0至12元')
    meter=test_meter or Meter(folder/'meter.sqlite',cap,{'live':cap})
    if keys is None:
        keys=[os.environ.get('QC_ROLE_'+str(i)) or secrets.token_hex(18) for i in range(3)]
        for i,k in enumerate(keys):
            if not os.getenv('QC_ROLE_'+str(i)):print(ROLE[i],k,flush=True)
    if len(set(keys))!=3 or min(map(len,keys))<14:raise ValueError('角色密码需独立且至少14字符')
    hashes=[generate_password_hash(k) for k in keys]
    app=Flask(__name__,static_folder=None)
    app.config['MAX_CONTENT_LENGTH']=530000
    tokens={}
    waiting={}
    reviewing=set()
    checkpoints={}
    active=set()
    lock=threading.Lock()
    fails=defaultdict(deque)
    def auth(f):
        @wraps(f)
        def wrapped(*args,**kwargs):
            role,expiry=tokens.get(request.headers.get('X-Session'),(-1,0))
            if expiry<time.monotonic():return jsonify(error='请先登录'),401
            return f(role,*args,**kwargs)
        return wrapped
    @app.before_request
    def guard():
        if request.host.split(':')[0] not in ('127.0.0.1','localhost'):return jsonify(error='只允许本机'),403
        if request.method=='POST' and (request.headers.get('Origin')!=request.host_url.rstrip('/') or not request.is_json):return jsonify(error='需同源请求'),403
    @app.after_request
    def protect(r):
        r.headers['Cache-Control']='no-store'
        r.headers['X-Content-Type-Options']='nosniff'
        r.headers['X-Frame-Options']='DENY'
        return r
    @app.errorhandler(ValueError)
    @app.errorhandler(TypeError)
    @app.errorhandler(KeyError)
    @app.errorhandler(PermissionError)
    @app.errorhandler(Stop)
    def fail(e):
        if isinstance(e,PermissionError):return jsonify(error='当前账号无权执行'),403
        if isinstance(e,Stop):return jsonify(error=str(e)),409
        return jsonify(error='请核查必填项、正值、重复测点、单位、记录号和日期'),400
    @app.get('/')
    def home():return redirect('/studio/desk7.html')
    @app.get('/studio/')
    @app.get('/studio/<name>')
    def file(name='desk7.html'):
        return send_from_directory(DOC,name)
    @app.post('/v7/login')
    def login():
        i=PROFILES.index(request.json['user'])
        q=fails[i]
        while q and q[0]<time.monotonic()-60:q.popleft()
        if len(q)>=8:return jsonify(error='稍后再试'),429
        if not check_password_hash(hashes[i],text(request.json['password'],150)):
            q.append(time.monotonic());return jsonify(error='账号或口令错误'),401
        sid=secrets.token_urlsafe(28)
        tokens[sid]=(i,time.monotonic()+3600)
        return jsonify(sid=sid,role=i,online=bool(access() and os.getenv('QC_ALLOW_AI')=='1' and cap>0 and (os.getenv('QC_PROFILE')!='contest' or i==2)),route=current(),contest=os.getenv('QC_PROFILE')=='contest')
    @app.post('/v7/logout')
    def logout():
        tokens.pop(request.headers.get('X-Session'),None)
        return jsonify(ok=True)
    @app.get('/v7/orders')
    @app.get('/v7/<kind>')
    @auth
    def listing(role,kind='orders'):
        with closing(database(path)) as db:
            if kind=='version':
                q=db.execute('SELECT data FROM history WHERE id=? AND rev=?',(request.args['id'],int(request.args['rev']))).fetchone()
                return jsonify(json.loads(q[0]) if q else None)
            rows=[json.loads(r[0]) for r in db.execute('SELECT data FROM orders ORDER BY rowid DESC')]
        if kind=='ledger.xlsx':
            return send_file(sheet(rows),download_name='quality.xlsx',as_attachment=True)
        return jsonify(rows)
    @app.post('/v7/change')
    @auth
    def action(role):
        with closing(database(path)) as db,db:
            db.execute('BEGIN IMMEDIATE')
            p=request.json
            key=p.pop('requestId',None)
            if key:
                if not isinstance(key,str) or len(key)!=36:raise ValueError('requestId')
                import hashlib
                body=hashlib.sha256(json.dumps([role,p],sort_keys=True).encode()).hexdigest()
                duplicate=db.execute('SELECT body,ref FROM received WHERE id=?',(key,)).fetchone()
                if duplicate:
                    if duplicate['body']!=body:raise Stop('重复请求内容冲突')
                    return jsonify(json.loads(db.execute('SELECT data FROM orders WHERE id=?',(duplicate['ref'],)).fetchone()[0]))
            obj=change(db,p.get('id'),role,p)
            if key:db.execute('INSERT INTO received VALUES(?,?,?)',(key,body,obj['id']))
            return jsonify(obj)
    @app.post('/v7/decision')
    @auth
    def decision(role):
        if role!=0:raise PermissionError
        with lock:
            q=waiting.get(request.json['ticket'])
            if not q or q['sid']!=request.headers['X-Session'] or q['gate'].is_set():raise Stop('核对请求已关闭')
            q['confirmed']=request.json.get('confirmed') is True
            q['gate'].set()
        return jsonify(ok=True)
    @app.post('/v7/inches')
    @auth
    def verify_inches(role):
        if role!=0:raise PermissionError
        from pin92 import load_csv
        try:return jsonify(items=load_csv(request.json['csv'],request.json.get('band',2)))
        except Exception:raise Stop('请核对英寸表头、行号、预警带与四位小数')
    @app.post('/v7/import91')
    @auth
    def load_records(role):
        if role!=0:raise PermissionError
        try:
            records=decode_file(request.json)
        except Exception:raise Stop('文件解析失败，请核对模板、有效日期、测点顺序与单位')
        return jsonify(records=records)
    @app.post('/v7/photo9')
    @auth
    def preview_photo(role):
        if role!=0:raise PermissionError
        import base64
        from PIL import Image
        try:
            buf=base64.b64decode(request.json['image'],validate=True)
            with Image.open(io.BytesIO(buf)) as im:
                if im.format not in ('JPEG','PNG') or im.width*im.height>4000000:raise ValueError
                im.verify()
        except Exception:raise ValueError('图片不可用')
        try:
            from photo91 import parse_photo
            return jsonify(parse_photo(buf))
        except ImportError:raise Stop('本机未安装可选 OCR 依赖，请手工核对')
        except Exception:raise Stop('无法完成识别，请核对原件')
    @app.post('/v7/sheet16')
    @auth
    def check_sheet16(role):
        from sheet16 import inspect_form
        if role!=0:raise PermissionError
        p=request.json
        if not isinstance(p,dict):raise ValueError
        if p.get('mode')=='offline':return jsonify(inspect_form(p))
        if not (p.get('consent') is True and cap>0 and os.getenv('QC_ALLOW_AI')=='1' and access()):
            raise Stop('外部读表未启用，仍可使用本机抄件核对')
        if os.getenv('QC_PROFILE')=='contest':raise Stop('赛事模式禁止上传图片')
        token=('read16',request.headers.get('X-Session'))
        with lock:
            if token in active:raise Stop('读表核对进行中')
            active.add(token)
        try:
            job='read16-'+uuid.uuid4().hex
            return jsonify(inspect_form(p,lambda *a:meter.call(job,'live',*a)))
        finally:
            with lock:active.discard(token)
    @app.post('/v7/audit')
    @auth
    def second_opinion(role):
        from review13 import prompt,audit_group
        import requests
        import hashlib
        p=request.json
        if role!=2 or not isinstance(p,dict) or (p.get('consent') is not True and p.get('localOnly') is not True):raise PermissionError
        with closing(database(path)) as db:
            row=db.execute('SELECT data FROM orders WHERE id=?',(text(p['id'],48),)).fetchone()
        if not row:raise ValueError('工单不存在')
        order=json.loads(row[0])
        if order['rounds'] or order['rev']!=p.get('rev'):raise Stop('只允许复测前的最新首检版本')
        transcript=p.get('purpose')=='transcript'
        if transcript:
            if p.get('localOnly') is True or p.get('contest') is not True or p.get('consent') is not True:raise PermissionError
            if not isinstance(p.get('lines'),str) or any(k not in ('id','rev','consent','contest','purpose','lines') for k in p):
                raise ValueError('请仅提供脱敏的测量抄件')
            import transcript16 as tr
            tr.check_ids(p['lines'],order['rows'])
        else:
            if 'purpose' in p:raise ValueError('核证类型无效')
            if not isinstance(p['draft'],list) or len(p['draft'])!=8:raise ValueError('需要八段')
            record=dict(id='A1',docs=[order['station'],dict(rows=order['rows'],state='仅有首检数据，无处置、复测、原因及授权凭证')],draft=[text(s,350) for s in p['draft']])
        if p.get('localOnly') is True:
            local_scope=[str(path),order['id'],order['rev'],order['station'],role]
            kwargs=dict(scope=local_scope,refresh=p.get('refresh') is True)if analyze.__module__=='review14'else {}
            if p.get('brief16') is True:
                if any(k not in ('id','rev','draft','localOnly','brief16') for k in p):
                    raise ValueError('本机初筛和模型核查不能混用')
                import fast16
                result=dict(fast16.review(None,order['rows'],record['draft'],mode='triage'),fast16=True)
            elif p.get('focus16') is True:
                import review14,fast16
                try:result=dict(fast16.review(review14.engine,order['rows'],record['draft']),fast16=True)
                except Exception as ex:raise Stop('本机分段核查不可用，请使用程序预检并人工复核。') from ex
            elif p.get('quickEvidenceAI') is True:
                import review14
                from evidencequick14 import suggest
                if analyze.__module__!='review14' or review14.engine is None:
                    raise ValueError('本机模型未配置，仍可只用程序快速预检')
                try:
                    result=dict(suggest(review14.engine,record['draft']),needsHuman=True)
                except Exception as ex:
                    raise ValueError('本机凭证速查不可用，不产生审核结论') from ex
            elif p.get('evidencePreview') is True:
                from preview14 import preview
                result=preview(order['rows'],record['draft'])
            elif p.get('measurementsOnly') is True:
                from clauses14 import first_pass
                result=first_pass(order['rows'])
            else:
                result=analyze(order['rows'],record['draft'],**kwargs)
            with closing(database(path)) as db:
                latest=db.execute('SELECT data FROM orders WHERE id=?',(order['id'],)).fetchone()
            if not latest or json.loads(latest[0])!=order:raise Stop('核查期间原单改变，请重载工单后重新核查')
            return jsonify(rev=order['rev'],localOnly=True,**result)
        if os.getenv('QC_PROFILE')=='contest' or p.get('contest') is True:
            import contest16 as h
            if not (h.enabled() and p.get('contest') is True and p.get('consent') is True and
                    os.getenv('QC_ALLOW_AI')=='1' and cap>0 and access()):
                raise Stop('需启用专用模式并逐次同意发送脱敏数据')
            if transcript:
                prompt16=tr.question(p['lines'])
                key=h.fingerprint(order,pack([tr.SCHEME,prompt16,order['rows']]))
            else:
                prompt16=h.question(order['rows'],record['draft'])
                key=h.fingerprint(order,pack([prompt16,record['draft'],order['rows']]))
            with lock:
                if key in reviewing:raise Stop('同一版本正在审核')
                reviewing.add(key)
            try:
                with closing(database(path)) as db:
                    old=db.execute('SELECT body FROM audit8 WHERE id=?',(key,)).fetchone()
                    if old:
                        latest=db.execute('SELECT data FROM orders WHERE id=?',(order['id'],)).fetchone()
                        if not latest or json.loads(latest[0])!=order:raise Stop('原单已变化，请重载后核证')
                        return jsonify(**json.loads(old[0]),cached=True)
                obj,trace=meter.contest('audit16-'+uuid.uuid4().hex,prompt16,h.MAX_OUT) if prompt16 else ({},None)
                reviewed=(tr.review(order['rows'],p['lines'],obj) if transcript
                    else h.combine(order['rows'],record['draft'],obj))
                body=dict(result=reviewed,traces=[trace] if trace else [],rev=order['rev'],contest=True)
                with closing(database(path)) as db,db:
                    db.execute('BEGIN IMMEDIATE')
                    latest=db.execute('SELECT data FROM orders WHERE id=?',(order['id'],)).fetchone()
                    if not latest or json.loads(latest[0])!=order:raise Stop('原单已变化，请重载后核证')
                    db.execute('INSERT OR IGNORE INTO audit8 VALUES(?,?)',(key,pack(body)))
                return jsonify(**body,cached=False)
            except Stop:raise
            except Exception as exc:raise Stop('未获取完整核证结果，请转人工') from exc
            finally:
                with lock:reviewing.discard(key)
        traces=[]
        job=uuid.uuid4().hex
        faults=[]
        def check(g):
            if 'TLS' in faults:return {}
            try:output,trace=meter.call(job,'live','D',prompt(g),210)
            except requests.exceptions.SSLError:
                faults.append('TLS')
                return {}
            except (requests.Timeout,requests.ConnectionError,TimeoutError,ConnectionError,json.JSONDecodeError) as ex:
                faults.append(type(ex).__name__)
                return {}
            traces.append(trace)
            return output
        key=hashlib.sha256(pack([order['id'],order['rev'],record,current(),'v15.0-semantics-1']).encode()).hexdigest()
        with lock:
            if key in reviewing:raise Stop('同一版草稿正在核查，稍后重取结果')
            reviewing.add(key)
        try:
            with closing(database(path)) as db:
                cached=db.execute('SELECT body FROM audit8 WHERE id=?',(key,)).fetchone()
                if cached:return jsonify(**json.loads(cached[0]),cached=True)
            result=audit_group([record],check)[0]
            response=dict(result=result,traces=traces,rev=order['rev'],faults=faults,
                          pending=result['block'] is None,
                          action='保留首检版本，核实连接后重新核查' if result['block'] is None else '提交人工核查')
            with closing(database(path)) as db,db:
                db.execute('BEGIN IMMEDIATE')
                if db.execute('SELECT rev FROM orders WHERE id=?',(order['id'],)).fetchone()[0]!=order['rev']:
                    raise Stop('工单版本已变化，请重查')
                if result['block'] is not None:
                    db.execute('INSERT OR IGNORE INTO audit8 VALUES(?,?)',(key,pack(response)))
            return jsonify(**response,cached=False)
        except Stop:raise
        except Exception:raise Stop('审核未完成，请保留原稿并人工核查')
        finally:
            with lock:reviewing.discard(key)
    @app.post('/v7/live')
    @auth
    def live(role):
        if os.getenv("QC_PROFILE")=="contest":raise Stop("赛事模式仅向质量主管开放 8D 与抄件核证")
        if role!=0:raise PermissionError
        if request.json.get('consent') is not True:raise PermissionError
        item=parse_order(request.json)
        evidence=request.json.get('proof91')
        if item['mode']=='sheet' and request.json.get('auto91') is True:
            from proof91 import validate as check91
            band=request.json.get('band91',2)
            if type(band)!=int or not 1<=band<=100:raise ValueError('预警带')
            critical=request.json.get('critical91') is True
            if evidence is not None:
                records=check91(evidence['records'])
                if records[0]['serial']!=item['serial']:raise Stop('工件编号与表号不符')
                critical=critical or any(r['critical']=='1' for r in records)
            item.update(auto91=True,critical91=critical,low91=request.json.get('low91') is True,band91=band)
        job=uuid.uuid4().hex
        owner=request.headers['X-Session']
        source=parse_source(request.json)
        with closing(database(path)) as db:check_prior(db,source)
        if item['mode']=='order':
            if not item['rows']:raise ValueError('缺测点')
            item['rows']=normalize([r+['mm'] for r in item['rows']])
        import hashlib,requests
        scope=hashlib.sha256(pack([owner,current(),item,source,evidence]).encode()).digest()
        resume=request.json.get('resume') is True
        def stream():
            with lock:
                for k in list(checkpoints):
                    if checkpoints[k][0]<=time.monotonic():del checkpoints[k]
                busy=scope in active
                if not busy:
                    active.add(scope)
                    prior=checkpoints.pop(scope,(0,{}))[1] if resume else {}
                    checkpoints.pop(scope,None)
            if busy:
                yield pack(dict(step='stop',error='同一份资料正在分析，请勿重复提交'))+'\n'
                return
            events=[];saved={}
            def store_step(args):
                k=hashlib.sha256(pack(args).encode()).digest()
                if k in prior:
                    data,trace=prior[k]
                    value=data,dict(trace,reused=True)
                else:value=meter.call(job,'live',*args)
                with lock:saved[k]=value
                return value
            try:
                def invoke(*args):
                    import requests
                    try:return store_step(args)
                    except (ValueError,TimeoutError,ConnectionError,requests.Timeout,requests.ConnectionError) as exc:
                        if isinstance(exc,ValueError) and not isinstance(exc,json.JSONDecodeError) and str(exc)!='duplicate':raise
                        return store_step(args)
                from repair81 import guarded
                repairs=[]
                def checked(*args):
                    return guarded(invoke,repairs,*args)
                proof=None
                for event in pipeline(item,checked):
                    if repairs:
                        event['repairs']=list(repairs)
                        repairs.clear()
                    if event['step']=='compute':
                        rows=event['rows']
                        if all(rows):
                            event['source']=source
                            issues=compare_source(rows,source)
                            if evidence is not None:
                                proof=verify91(rows,evidence)
                                event['recordDigest']=proof['sha256']
                            elif item.get('auto91'):
                                from proof91 import risk
                                measures=[[convert(v,'mm') for v in row] for row in rows]
                                if item['critical91'] or item['low91'] or risk(measures,item['band91']):
                                    issues.append('高风险读数需要量具原始记录与独立图纸核对')
                            if issues:
                                yield pack(dict(event,conflicts=issues))+'\n'
                                raise Stop('；'.join(issues))
                        if all(rows) and any(r['code']!='N' for r in event['decision']):
                            q=dict(sid=owner,gate=threading.Event(),confirmed=False)
                            ticket=secrets.token_urlsafe(24)
                            with lock:waiting[ticket]=q
                            try:
                                yield pack(dict(**event,ticket=ticket))+'\n'
                                if not q['gate'].wait(120) or not q['confirmed'] or tokens.get(owner,(-1,0))[1]<=time.monotonic():
                                    raise Stop('人工未确认，后续调用已停止')
                            finally:
                                with lock:waiting.pop(ticket,None)
                            events.extend([event,dict(step='confirmed',by='inspect',at=now())])
                            yield pack(events[-1])+'\n'
                            continue
                    if event['step']=='writer':
                        event['evidenceReview']=analyze(rows,event['draft'])
                        event['checks']=event['evidenceReview']['reasons']
                    if event['step']=='ready':
                        final=analyze(rows,event['result']['draft'])
                        event['evidenceReview']=final
                        if final['local']:raise Stop('本地核查发现未获支持的断言，请人工复核')
                        if final['manual']:raise Stop('请人工确认未能解析的段落 '+','.join('D'+str(k) for k in final['manual']))
                    events.append(event)
                    if event['step']=='ready':
                        results=next(x for x in events if x['step']=='compute')
                        data=dict(station=item['station'],note=item['note'],rows=results['rows'],events=events)
                        if proof:data['proof91']=proof
                        with closing(database(path)) as db,db:db.execute('INSERT INTO draft VALUES(?,?)',(job,pack(data)))
                        event['draftId']=job
                    yield pack(event)+'\n'
            except Exception as e:
                import requests
                recoverable=isinstance(e,(requests.Timeout,requests.ConnectionError,TimeoutError,ConnectionError)) and bool(saved)
                if recoverable:
                    with lock:
                        if len(checkpoints)>=12:checkpoints.pop(next(iter(checkpoints)))
                        checkpoints[scope]=(time.monotonic()+600,saved)
                why=('网关超时' if isinstance(e,requests.Timeout) else '连接中断' if isinstance(e,requests.ConnectionError)
                     else '响应格式无效' if isinstance(e,(ValueError,TypeError,KeyError)) else '处理未完成')
                yield pack(dict(step='stop',canResume=recoverable,error=str(e) if isinstance(e,Stop) else why+'，请核对输入并重试'))+'\n'
            finally:
                with lock:active.discard(scope)
        return Response(stream(),mimetype='application/x-ndjson')
    return app
if __name__=='__main__':
    directory=Path(os.getenv('QC_HOME',str(Path.home()/'.workorder-qc')))
    if len(sys.argv)>1:
        cmd,name=sys.argv[1:]
        a=directory/'workflow.sqlite';b=Path(name)
        if cmd=='restore':a,b=b,a
        if cmd not in ('restore','backup') or not a.is_file() or b.exists():raise SystemExit('请指定存在的源和空白目标，恢复前请先停止服务并移开原库')
        b.parent.mkdir(parents=True,exist_ok=True)
        with closing(sqlite3.connect(a)) as src,closing(sqlite3.connect(b)) as dest:
            if src.execute('PRAGMA integrity_check').fetchone()[0]!='ok' or not src.execute("SELECT 1 FROM sqlite_master WHERE name='history'").fetchone():raise SystemExit('无效数据库')
            src.backup(dest)
    else:
        app=create_app(directory)
        print('http://127.0.0.1:5197/studio/desk7.html',flush=True)
        if os.getenv('QC_CONTAINER')=='1':
            from waitress import serve
            serve(app,host='0.0.0.0',port=5197,threads=6,max_request_body_size=530000)
        else:app.run(host='127.0.0.1',port=5197,threaded=True)
