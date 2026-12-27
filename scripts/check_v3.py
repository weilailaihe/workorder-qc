"""Regression at the public JavaScript / local API boundary. No API key or model requests."""
import json,subprocess,os,sys,tempfile,base64
from pathlib import Path
from unittest.mock import patch
from score_cards import root,verify,rows,verdict
from reading import RATES
import studio as s
from routing import smart,escalate
def test():
    verify()
    cards=json.loads((root/'docs/round3.json').read_text(encoding='utf8'))['cards']
    hold=json.loads((root/'docs/hold.json').read_text(encoding='utf8'))
    assert len(hold['cases'])==36 and not {x['sha'] for x in cards}&{x['sha'] for x in hold['cases']}
    scores={k:[0,0,0,0] for k in ('D','Q','DQ')}
    for c in hold['cases']:
        assert c['D']['input_sha']==c['Q']['input_sha']
        a=c['layout']
        for t,d,q in zip(rows(c['raw'],a),rows(c['D']['out'],a),rows(c['Q']['out'],a)):
            for k,v in [('D',d),('Q',q),('DQ',d if d==q else None)]:
                scores[k][2 if not v else int(t!=v)]+=1
                scores[k][3]+=int(verdict(t)=='外' and verdict(v)=='内')
    assert scores==hold['counts']
    receipts=[(m,c[m]['usage']) for c in cards+hold['cases']+list(hold['smoke'].values()) for m in 'DQ' if c.get(m)]
    assert len(receipts)==219 and sum(sum(u) for m,u in receipts)==hold['tokens']
    assert abs(sum(sum(i*j for i,j in zip(u,RATES[m]))/1e6 for m,u in receipts)-hold['estimated'])<1e-8
    print('PASS 216 held-out rows, 219 receipts, token totals and fees')
    pairs=[(c['layout'],c[k]['out'] if k else c['raw']) for c in cards for k in ('','O','D','Q')]
    code="""const parse=require('./docs/station.js');const p=JSON.parse(require('fs').readFileSync(0,'utf8'));
    console.log(JSON.stringify(p.map(([a,o])=>o.length!==6?Array(6).fill(null):o.map(v=>{let r=parse(v,a);return r?[r.lo,r.hi,r.value].map(x=>Math.round(Number(x)*1000)):null}))));"""
    actual=json.loads(subprocess.check_output(['node','-e',code],input=json.dumps(pairs).encode(),cwd=root))
    assert actual==[[list(x[1:]) if x else None for x in rows(o,a)] for a,o in pairs]
    for c in cards:
        with patch('routing.query',side_effect=lambda img,m:c[m]) as call:
            r=smart('image',dict(layout=c['layout'],ocr=c['O']['out']),lambda:None)
            assert call.call_count==1+int(escalate(c['O']['out'],c['Q']['out'],c['layout']))
    print('PASS 1,728 browser/Python row pairs and all routing decisions')
    with tempfile.TemporaryDirectory() as td,patch.dict(s.app.config,DB=str(Path(td)/'test.db')):
        row=dict(name='外径',lo='20.005',hi='20.045',value='20.004',delta='0.001',kind='低于下限',border=False,out=True)
        data=dict(owner='质检',rows=[row],focus=row,photo=None,sample=False,kb=[],proof='')
        gauge=dict(type='外径千分尺',res='1',u='2',cal='有效')
        def call(action,role,seq,**kw):
            host='http://127.0.0.1:5191'
            with s.app.test_client() as c:
                return c.post('/studio-api/'+action,base_url=host,headers={'Origin':host,'X-Role-Key':s.keys[role]},json=dict(ticket='loop',version=seq,data=data,**kw))
        assert call('step',0,0).status_code==200
        for i,(x,g) in enumerate([('20.004',gauge),('20.007',gauge),('20.025',dict(gauge,cal='过期')),('20.025',dict(gauge,res='10')),('20.025',gauge)]):
            seq=1+i*2
            data['proof']='量具 G-11 / 复测 '+x+' mm，'+('仍然超差，继续隔离' if i==0 else '复测在区间内，待主管确认')+'。模拟工件复测并留存原始记录'
            assert call('step',1,seq).status_code==400
            assert call('step',1,seq,gauge=g).status_code==200
            assert call('return',1,seq+1,reason='模拟复核退回').status_code==403
            r=call('step',2,seq+1)
            if i==4:break
            assert r.status_code==409
            assert call('return',2,seq+1,reason='').status_code==400
            assert call('return',2,seq+1,reason='待补充第%d次记录'%i).status_code==200
            assert call('return',2,seq+1,reason='重复操作应拒绝').status_code==409
        j=r.get_json()
        assert r.status_code==200 and j['phase']==3 and j['version']==11 and len(j['trail'])==11
        assert '20.004' in j['trail'][1]['text'] and '20.025' in j['trail'][-2]['text']
        assert call('return',2,11,reason='不能重开已归档记录').status_code==409
        print('PASS 4 returns, 5 inspections, guard band, calibration, resolution, audit and immutable archive')
        with patch.dict(os.environ,QC_ALLOW_AI='1',OPC_KEY='dummy'),patch('routing.query',return_value=cards[0]['Q']) as q:
            arg=dict(consent=True,layout=0,ocr=cards[0]['Q']['out'],image='data:image/jpeg;base64,'+base64.b64encode((root/'docs/R00.jpg').read_bytes()).decode())
            s.calls.clear()
            assert call('smart',1,0,**arg).status_code==403
            assert call('smart',0,0,**dict(arg,consent=False)).status_code==502 and not q.called
            assert call('smart',0,0,**dict(arg,ocr=[])).status_code==200 and q.call_count==2
            assert call('smart',0,0,**dict(arg,ocr=[])).status_code==429 and q.call_count==3
            print('PASS image consent, role and request limit on escalation')
if __name__=='__main__':test()

