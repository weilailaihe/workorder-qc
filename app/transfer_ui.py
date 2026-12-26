from pathlib import Path
from contextlib import closing
from datetime import datetime
import json
from flask import request,send_file,abort,jsonify
root=Path(__file__).parent
def read(name):return json.loads((root/name).read_text(encoding='utf-8-sig'))
def view():
    data=[]
    for i,f in enumerate(['station.json','station-extra.json']):
        for x in read(f)['rows']:
            keys=['m','op','key','y','ref','ai','base','rel','aiTop','baseTop','fixedTop','relTop','aiRank','relRank']
            data.append({k:x.get(k) for k in keys}|dict(part=i))
    return [data,read('visual-transfer.json')]
def build():
    return (root/'transfer.tpl').read_text(encoding='utf-8-sig').replace('DATA_JSON',json.dumps(view(),ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c'))
def register(app,db,save,rules):
    @app.get('/transfer')
    def transfer():return send_file('transfer.html')
    @app.post('/transfer/order/<key>')
    def order(key):
        rows,images=view()
        found=next((r for r in rows if r['key']==key),None)
        if not found:abort(404)
        x=found
        cal=request.args.get('cal')=='1'
        if cal and x['ref']:abort(400)
        key=key+('-R' if cal else '-D')
        field='rel' if cal else 'ai'
        mode='正常参考校准' if cal else '直接迁移'
        machine=x['m'];op=x['op']
        note=f"博世公开振动样本 {x['key']}。{machine} 工序 {op}。{mode}得分 {x[field]:.4f}，本组第 {x[field+'Rank']} 位。"+('进入优先队列。' if x[field+'Top'] else '未进入优先队列。')+'核对工序振动及质量记录，不能据此判定产品不合格。'
        _,cause,verify,action=rules['待复核']
        d=dict(img='',visual='',note=note,log=dict(mode='本地机床留出回放',time=datetime.now().isoformat(timespec='seconds'),sample=key,score=x[field]),kind='待复核',flags=['教学工单，复核依据应区分过程异常与产品缺陷。'],part='数控铣床 '+machine,step=op,batch='CNC-'+key,qty='待补',owner='待指派',due='',done=False,demo=True,proof='',refs=[],verify=verify,cause=cause,action=action,evidence='',station=key)
        with closing(db()) as c:
            c.execute('begin immediate')
            for i,b in c.execute('select id,data from orders'):
                if json.loads(b).get('station')==key:return jsonify(id=i)
            return save(c,d)
if __name__=='__main__':(root/'transfer.html').write_text(build(),encoding='utf8')

