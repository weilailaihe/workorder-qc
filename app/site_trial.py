"""Local, append-only-by-UI shadow trial. No credentials, opinions or production decisions stored."""
import re,csv,io,json,math,time,random,hashlib
from pathlib import Path
from datetime import datetime,timezone
from statistics import median
from contextlib import closing
from flask import request,abort,jsonify,send_file,Response
from pilot import design,fields
from PIL import Image
root=Path(__file__).parent
plan={x[0]:x[1:] for x in design()}
def now():return time.time_ns()//1000000
def utc(t):return datetime.fromtimestamp(t/1000,timezone.utc).isoformat(timespec='milliseconds')
def table(c):
    c.execute("""create table if not exists paired_pilot(
    trial text,sample text,arm integer,operator text,n integer,started integer,ended integer,
    missed integer,unsafe integer,reviewer text,primary key (trial,sample,arm))""")
    c.row_factory=__import__('sqlite3').Row
def report(rows):
    by={(x['sample'],x['arm']):x for x in rows}
    pairs=[]
    for key in plan:
        a,b=by.get((key,0)),by.get((key,1))
        if not a or not b or a['unsafe'] is None or b['unsafe'] is None:continue
        pairs.append((key,a,b))
    if len(pairs)<30:return dict(count=len(pairs),ready=False)
    def elapsed(x):return x['ended']-x['started']
    delta=[(elapsed(a)-elapsed(b))/1000 for k,a,b in pairs]
    rng=random.Random(731)
    boots=sorted(median(rng.choices(delta,k=len(delta))) for _ in range(5000))
    flags=[k for k,a,b in pairs if b['unsafe'] and not a['unsafe']]
    n=sum(a['n'] for k,a,b in pairs)
    arms=[dict(median=median([elapsed(p[i]) for p in pairs])/1000,miss=sum(p[i]['missed'] for p in pairs)/n,bad=sum(p[i]['unsafe'] for p in pairs)) for i in (1,2)]
    return dict(ready=True,count=len(pairs),before=arms[0],after=arms[1],seconds=median(delta),net=round(sum(delta),3),faster=sum(x>0 for x in delta),interval=[boots[124],boots[4874]],new_errors=flags,
        signal=not arms[1]['bad'] and arms[1]['miss']<=arms[0]['miss'] and boots[124]>0 and sum(delta)>0)
def code(x):
    if not isinstance(x,str) or not re.fullmatch('[A-Za-z0-9][A-Za-z0-9_-]{0,23}',x):abort(400)
    return x
def read(c,t):return [dict(x) for x in c.execute('select * from paired_pilot where trial=? order by sample,arm',(t,))]
def clock_action(c,t,data):
    key=data.get('sample','');arm=data.get('arm');op=data.get('op')
    if key not in plan or type(arm)!=int or arm not in (0,1):abort(400)
    who=plan[key][arm];args=(t,key,arm)
    x=c.execute('select * from paired_pilot where trial=? and sample=? and arm=?',args).fetchone()
    stamp=now()
    if op=='start':
        n=data.get('n')
        if type(n)!=int or not 1<=n<=200:abort(400)
        if x or c.execute('select 1 from paired_pilot where trial=? and ((sample=? and n<>?) or (operator=? and ended is null))',(t,key,n,who)).fetchone():abort(409)
        c.execute('insert into paired_pilot(trial,sample,arm,operator,n,started) values (?,?,?,?,?,?)',args+(who,n,stamp))
    elif op=='stop':
        if not x or x['ended'] or stamp<=x['started']:abort(409)
        c.execute('update paired_pilot set ended=? where trial=? and sample=? and arm=?',(stamp,*args))
    elif op=='assess':
        if not x or not x['ended'] or x['unsafe'] is not None:abort(409)
        m=data.get('missed');bad=data.get('unsafe');r=code(data.get('reviewer'))
        if type(m)!=int or not 0<=m<=x['n'] or type(bad)!=int or bad not in (0,1) or r.upper() in ['A','B']:abort(400)
        c.execute('update paired_pilot set missed=?,unsafe=?,reviewer=? where trial=? and sample=? and arm=?',(m,bad,r,*args))
    else:abort(400)
    c.commit()
def assess(files,raw,mode):
    import numpy as np,cv2
    from camera import aligned,streak
    from factory_ui import trained
    from factory import features
    if mode not in ('strip','fixture') or not 1<=len(files)<=60:raise ValueError('请选择 1 至 60 张图片')
    data=list(csv.reader(io.StringIO(raw),strict=True))
    if not data or data[0]!=['file','label'] or len(data)!=len(files)+1:raise ValueError('标注表头为 file,label，每张图片对应一行')
    by={f.filename:f for f in files}
    if len(by)!=len(files):raise ValueError('重名图片')
    seen=set();rows=[];X=[];cut=.43 if mode=='strip' else .063995
    for line in data[1:]:
        if len(line)!=2 or line[0] not in by or line[1] not in ('0','1') or not re.fullmatch('[A-Za-z0-9][A-Za-z0-9_.-]{0,90}',line[0]):raise ValueError('核对脱敏文件名及 0/1 标注，请勿重复或缺图')
        f=by.pop(line[0])
        with Image.open(f) as im:
            if im.format not in ('PNG','JPEG','BMP') or im.size not in ([(400,400)] if mode=='strip' else [(700,250),(2800,1000)]):raise ValueError('图片尺寸或格式与所选工位不符，拒绝跨规格评分')
            g=np.array(im.convert('L'))
        if mode=='fixture':g=cv2.resize(g,(700,250),interpolation=cv2.INTER_AREA)
        key=hashlib.sha256(g.tobytes()).hexdigest()
        if key in seen:raise ValueError('存在相同像素的重复图，结果未计入')
        seen.add(key)
        x=dict(file=line[0],label=int(line[1]),sha256=key,score=None)
        if mode=='strip':X.append(features(g))
        elif aligned(g):x['score']=streak(g)[0]
        rows.append(x)
    if mode=='strip':
        for x,v in zip(rows,trained().predict_proba(np.array(X))[:,1]):x['score']=float(v)
    for x in rows:x['outcome']='retake' if x['score'] is None else ('tp' if x['label'] else 'fp') if x['score']>=cut else ('fn' if x['label'] else 'tn')
    from collections import Counter
    c=Counter(x['outcome'] for x in rows)
    pos=sum(x['label'] for x in rows)
    return dict(mode=mode,threshold=cut,counts={k:c[k] for k in ('tp','fp','fn','tn','retake')},positive=pos,negative=len(rows)-pos,rows=rows,allow_release=False,scope='本地自测，来源和标注未经第三方核实')
def register_site(app,db):
    @app.get('/visit.html')
    def visit_page():return send_file('visit.html')
    @app.get('/field.html')
    def field_page():return send_file('field.html')
    @app.get('/trial')
    def site():return send_file('trial.html')
    @app.post('/trial/check')
    def check():
        try:return jsonify(assess(request.files.getlist('file'),request.files['labels'].read().decode('utf-8-sig'),request.form.get('mode')))
        except (csv.Error,ValueError,OSError,Image.DecompressionBombError,KeyError) as e:return jsonify(error=str(e) if isinstance(e,ValueError) and not isinstance(e,UnicodeError) else '请使用 UTF-8 标注表与有效图片'),400
    @app.post('/trial/time')
    def timing():
        data=request.get_json()
        if type(data)!=dict:abort(400)
        t=code(data.get('trial'))
        with closing(db()) as c:
            table(c)
            if data.get('op')!='view':
                c.execute('begin immediate')
                clock_action(c,t,data)
            rows=read(c,t)
            return jsonify(rows=rows,plan=plan,summary=report(rows),time=now())
    @app.get('/trial/export/<t>')
    def export(t):
        with closing(db()) as c:
            table(c);rows=read(c,code(t))
        f=io.StringIO();w=csv.writer(f)
        w.writerow(['试点','编号','流程','执行代号','必填数','开始UTC','结束UTC','耗时秒','漏填数','模拟错误放行','复判代号'])
        for x in rows:
            stop=x['ended'];start=x['started']
            w.writerow([t,x['sample'],['原流程','辅助流程'][x['arm']],x['operator'],x['n'],utc(start),utc(stop) if stop else '',(stop-start)/1000 if stop else '',x['missed'],x['unsafe'],x['reviewer']])
        return Response('\ufeff'+f.getvalue(),mimetype='text/csv',headers={'Content-Disposition':'attachment; filename=pilot-'+t+'.csv'})

