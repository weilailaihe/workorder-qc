from pathlib import Path
import json,zipfile,base64
from functools import lru_cache
from flask import request,send_file,abort,jsonify
from datetime import datetime
from contextlib import closing
root=Path(__file__).parent
def records():
    return json.loads((root/'factory.json').read_text(encoding='utf8'))
def picture(name):
    with zipfile.ZipFile(root/'cr7-demo.zip') as z:return z.read('CR7-DET/CR7-DET/image/'+name)
def embed(data):return 'data:image/jpeg;base64,'+base64.b64encode(data).decode()
def build():
    source=records()
    audit=[json.loads(l) for l in (root/'field-main.jsonl').read_text(encoding='utf8').splitlines()]
    audit.extend(json.loads(l) for l in (root/'review-main.jsonl').read_text(encoding='utf8').splitlines())
    byname={a['name']:a for a in audit}
    with zipfile.ZipFile(root/'cr7-demo.zip') as z:
        for i,r in enumerate(source['rows']):
            r['id']=i
            r['image']=embed(z.read('CR7-DET/CR7-DET/image/'+r['name']))
            r['api']=byname.get(r['name'])
    page=(root/'factory.tpl').read_text(encoding='utf-8-sig').replace('DATA_HERE',json.dumps(source,ensure_ascii=False).replace('<',r'\u003c'))
    (root/'factory.html').write_text(page,encoding='utf8')
@lru_cache(maxsize=1)
def trained():
    from factory import fit
    return fit()
def register(app,db,save,rules):
    @app.get('/factory')
    def plant():return send_file('factory.html')
    @app.post('/factory/order/<int:i>')
    def create_from_image(i):
        from factory import features,decode
        data=records()
        if i>=len(data['rows']):abort(404)
        row=data['rows'][i];b=picture(row['name'])
        s=float(trained().predict_proba(features(decode(b))[None,:])[0,1])
        if abs(s-row['score'])>.00001:abort(409)
        order='优先复核' if s>=data['threshold'] else ('人工加查' if s>=.43 else '常规复核')
        _,cause,verify,action=rules['待复核']
        d=dict(img=embed(b),visual='CR7-DET 公开图像 · Jiang 和 Wang，CC BY 4.0',note=f'钢板图像 F{i+1:03} · 本机重算划伤分数 {s:.4f} · {order}',log=dict(mode='本地模型 · ExtraTrees',time=datetime.now().isoformat(timespec='seconds'),sample=i+1,score=s,threshold=data['threshold']),kind='待复核',flags=['分流只决定顺序，必须人工确认缺陷类别。'],part='冷轧钢板',batch=f'CR7-{i+1:03}',qty='待补',owner='待指派',step='表面检验',done=False,demo=True,proof='',refs=[],verify=verify,cause=cause,action=action,evidence='')
        for f in ('field-main.jsonl','review-main.jsonl'):
            rows=[json.loads(l) for l in (root/f).read_text(encoding='utf8').splitlines()]
            a=next((x for x in rows if x['name']==row['name']),None)
            if a:
                d['log'].update(suggested=a['label'],replay={k:a[k] for k in ('time','model','case','request_id','usage','gateway')})
                d['evidence']='主站历史回放 · '+a['case']+' · '+a['evidence']
        with closing(db()) as c:return save(c,d)
if __name__=='__main__':build()

