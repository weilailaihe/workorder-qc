from flask import request,abort,send_file,jsonify
from contextlib import closing
from datetime import datetime
from pathlib import Path
import io,json,zipfile,base64,re
from PIL import Image
root=Path(__file__).parent
def dataset():return json.loads((root/'inspection.json').read_text())
def build():
    from camera import audit,photo,photos
    from reference import evidence,comparison
    from control import rawlog
    prev={a['id']:a for a in rawlog()}
    d=dataset();api={a['id']:a for a in audit()+evidence()}
    with zipfile.ZipFile(root/'pairs.zip') as z:
        for x in d['rows']:
            x['pic']='data:image/png;base64,'+base64.b64encode(z.read(x['id']+'1.png')).decode()
            x['side']='data:image/png;base64,'+base64.b64encode(z.read(x['id']+'0.png')).decode()
            x['api']=api.get(x['id']);x['raw']=prev.get(x['id'])
            if x['api'] and x['api']['case'].startswith('C'):x['contrast']=comparison(photos(x['id'],z)[1])
    tpl=(root/'pairs.tpl').read_text(encoding='utf-8-sig')
    (root/'pairs.html').write_text(tpl.replace('DATA_HERE',json.dumps(d,ensure_ascii=False).replace('<',r'\u003c')),encoding='utf8')
def make_item(g,sid,batch,online,val,x0,y0,limit,rules):
        from camera import review,thumb,audit
        order='重点核查透光线' if val>=limit else '常规人工复核'
        log=dict(mode='本地定位与透光检测',time=datetime.now().astimezone().isoformat(timespec='seconds'),score=val,threshold=limit,point=[x0,y0],aligned=True)
        evidence=''
        flags=['专用机位试验，透光提示不得代替复检。']
        a=None
        if sid:
            from reference import evidence as refs_log
            a=next((a for a in audit()+refs_log() if a['id']==sid),None)
        elif online:
            try:a=review(g,True)
            except Exception as exc:
                log.update(error=type(exc).__name__);flags.append('模型未成功返回，仅有本机结果。')
        if a:
            log.update(input_mode='原始局部' if a.get('case','').startswith('M') else '局部亮度差与两张训练参照')
            log.update(suggested=a['label'],source='公开样本历史回放' if sid else '本次在线调用',model_result={k:v for k,v in a.items() if k not in ['pred','y','evidence']})
            evidence=('历史回放 · ' if sid else '')+a['evidence']
            if a['label']=='无法判断' or (val>=limit)!=bool(a['pred']):flags.append('两种意见不一致或无法判断，请对照原图复检。')
        _,cause,verify,action=rules['待复核']
        item=dict(img=thumb(g),visual='Pasanisi / Consorzio Intellimech · CC BY 4.0' if sid else '自填试验 · 本机缩略图',camera=True,note=f'{batch} · 透光分数 {val:.4f} · {order} · 观察点 ({x0}, {y0})',log=log,kind='待复核',flags=flags,part='冲压钣金件',batch=batch,qty='待补',owner='待指派',step='背光检查',done=False,demo=bool(sid),proof='',refs=[],verify='核对加强筋局部、孔位与成像条件',cause=cause,action=action,evidence=evidence)
        return item

def register_camera(app,db,save,rules):
    @app.post('/pairs/batch')
    def make_batch():
        from camera import aligned,streak,cv2,np
        from hashlib import sha256
        from concurrent.futures import ThreadPoolExecutor
        images=request.files.getlist('file')
        code=request.form.get('batch','').strip()
        if not re.fullmatch('[A-Za-z0-9_-]{1,24}',code) or request.form.get('fixture')!='on' or not 1<=len(images)<=30 or request.form.get('online'):abort(400)
        limit=dataset()['results']['local']['t']
        def task(pair):
            i,f=pair
            try:
                with Image.open(f) as im:
                    if im.size not in [(700,250),(2800,1000)] or im.format not in ('PNG','JPEG'):return None
                    g=cv2.resize(np.array(im.convert('L')),(700,250),interpolation=cv2.INTER_AREA)
                if not aligned(g):return None
                sig=sha256(g.tobytes()).hexdigest()
                item=make_item(g,'',code+'-'+str(i+1).zfill(2),False,*streak(g),limit,rules)
                return sig,item
            except (OSError,ValueError,Image.DecompressionBombError):return None
        with ThreadPoolExecutor(3) as pool:res=list(pool.map(task,enumerate(images)))
        fail=[i+1 for i,x in enumerate(res) if x is None]
        if fail:return jsonify(error='需重拍或核对尺寸，序号 '+','.join(map(str,fail))+'。本批未写入。'),422
        if len({x[0] for x in res})!=len(res):return jsonify(error='批内出现重复图，本批未写入。'),409
        with closing(db()) as c:
            c.execute('begin immediate')
            c.execute('create table if not exists camera_lots(code text primary key, ids text)')
            if c.execute('select 1 from camera_lots where code=?',(code,)).fetchone():return jsonify(error='该批号已建单，未重复写入。'),409
            ids=[];out=[]
            for sig,item in res:
                i=c.execute('insert into orders(data) values(?)',(json.dumps(item),)).lastrowid
                ids.append(i)
                out.append(dict(item,id=i))
            c.execute('insert into camera_lots values(?,?)',(code,json.dumps(ids)))
            c.commit()
        return jsonify(out)
    @app.get('/pairs')
    def pair_page():return send_file('pairs.html')
    @app.post('/pairs/order')
    def create_camera():
        from camera import review,aligned,streak,photos,thumb,audit,cv2,np
        d=dataset()
        sid=request.form.get('id','')
        f=request.files.get('file')
        online=request.form.get('online')=='on'
        if bool(sid)==bool(f) or (sid and online):abort(400)
        if sid:
            x=next((x for x in d['rows'] if x['id']==sid),None)
            if x is None:abort(404)
            with zipfile.ZipFile(root/'pairs.zip') as z:g=photos(sid,z)[1]
            batch='DEMO-'+sid
        else:
            batch=request.form.get('batch','').strip()
            if not re.fullmatch(r'[a-zA-Z0-9_-]{1,32}',batch) or request.form.get('fixture')!='on':abort(400)
            try:
                with Image.open(f) as im:
                    if im.size not in [(700,250),(2800,1000)] or im.format not in ('PNG','JPEG'):abort(400)
                    g=cv2.resize(np.array(im.convert('L')),(700,250),interpolation=cv2.INTER_AREA)
            except (OSError,ValueError,Image.DecompressionBombError):abort(400)
        if not aligned(g):return jsonify(error='定位孔位置或亮度异常，请检查机位、方向与曝光，再重拍。未上传，未建单。'),422
        val,x0,y0=streak(g)
        if sid and abs(val-x['light'])>1e-5:abort(409)
        limit=d['results']['local']['t']
        item=make_item(g,sid,batch,online,val,x0,y0,limit,rules)
        with closing(db()) as c:return save(c,item)
if __name__=='__main__':build()

