"""Offline checks of v6 release traces, browser engine and local guarded route."""
import os,json,subprocess,base64
from unittest.mock import patch
from metrics6 import root,docs,load,score_orders,glare,photos
from orders6 import oracle
import studio as s,service5 as server
from team6 import parse_order,check_tests,sections,Stop,inspect_rows,order_events
from light6 import whiteout
def refused(fn):
    try: fn()
    except (Stop,ValueError):return
    raise AssertionError('expected stop')
def main():
    for script in ['panel6','steel6','order6','audit6']:
        subprocess.run(['node','--check',str(docs/(script+'.js'))],check=True)
    trials=load('trials6.json')
    scored=score_orders(trials)
    assert [x['joint'] for x in scored.values()]==[77,49,73,99,82,99]
    assert trials[51]['F'][-1]['step']=='hold'
    for t in trials:
        c,d,ids=oracle(t['input'])
        for key in 'DEF':
            seq=t[key];last=seq[-1]
            if last['step']=='hold':continue
            assert seq[-2]['step']=='review' and not seq[-2]['flags'] and not seq[-2]['block']
            r=last['result']
            assert r['codes']==c and r['delta']==d and sorted(x[0] for x in r['tests'])==ids
            if key=='F':assert r['draft'][0].startswith('建议检验员')
            assert r['draft'][7].startswith('尚未批准')
    g=glare(load('glare6.json'))
    assert [g[k] for k in ('readable','raw_ok','gain_ok','candidate_ok','masked','rawMasked','gainMasked')]==[420,327,367,380,84,10,9]
    light=load('light6.json')
    assert len(light)==504 and all(t['flags']==([t['affected']] if t['sev']==5 else []) for t in light)
    shift=[o['new'] for o in load('shift6.json')]
    assert len(shift)==500 and all(t['flags']==([t['idx']] if t['mode']<2 else []) for t in shift)
    data=photos(load('photos6.json'),['D','Q','M','agree','route'])
    assert [[r[m]['correct'] for m in 'DQM'] for r in data.values()]==[[251,240,247],[215,203,215],[95,70,90]]
    steel=load('steel6.json')
    assert steel['train']==3802 and sum(x['guess']==x['y'] for x in steel['cases'])==182
    assert len(set(x['sha'] for x in steel['cases']))==210
    assert [x['sha'] for x in steel['cases']]==[h for p in load('photos6.json') if p['ref']['kind']=='strip' for h,y in p['ref']['items']]
    assert len(load('shelf6.json'))==52
    js="""const p=require('./panel6.js'),verify=require('node:assert/strict'),m=require('./steel6.js'),net=require('./steel6.json');
    for(let r of net.samples)verify.equal(m.classifySteel(r.features,net).label,net.cases[r.id].guess);
    for(let t of require('./trials6.json'))for(let k of 'DEF'){
      const r=t[k].at(-1);
      if(r.step==='ready')verify.ok(p.audit(t.input.rows,r.result));
    }
    let v=p.parse('19.95,20.05,19.949\\n19.95 20.05 20.050');
    verify.equal(p.calc(v)[0].delta,1);verify.equal(p.calc(v)[1].code,'B');
    let proof={1:{value:'20',gauge:'A',uncertainty:2},2:{value:'20.048',gauge:'B',uncertainty:2}};
    verify.equal(p.evidence(v,proof).pass,false);
    proof[2].value='20.047';verify.equal(p.evidence(v,proof).pass,true);
    delete proof[2];verify.throws(()=>p.evidence(v,proof));
    for(let raw of ['20,10,12','1 2 1.0001','1 2 NaN','1,,2'])verify.throws(()=>p.parse(raw));
    """
    subprocess.run(['node','-e',js],cwd=docs,check=True)
    refused(lambda:sections(['D1 待查']*8))
    refused(lambda:check_tests({'tests':[[1,'a','b']]},[1,3]))
    refused(lambda:check_tests({'tests':[[True,'a','b']]},[1]))
    assert whiteout((docs/'input5.jpg').read_bytes(),'HXLN')==[]
    trace=load('trace6.json')['events']
    assert sum(t['tokens'] for e in trace for t in e.get('traces',[]))==3664
    assert trace[-1]['result']['delta']==[5,0,1,0]
    base='http://127.0.0.1:5191';cl=s.app.test_client()
    o=trials[6]['input']|dict(consent=True,mode='order')
    def post(role=0,**kwargs):
        return cl.post('/studio-api/whole',base_url=base,json=o|kwargs,headers={'Origin':base,'X-Role-Key':s.keys[role]})
    def seq(**kwargs):return [json.loads(l) for l in post(**kwargs).data.splitlines()]
    def fake(m,p,lim,img=None):
        if '独立审核' in p:return dict(block=[],reason='待核'),dict(model=m)
        if '作为报告起草人' in p:return dict(draft=['已归责','已放行','建议暂扣','原因待核','计划','待复测','预防','已结案']),dict(model=m)
        if '作为工程师' in p:return dict(tests=[[n,'待核','同件复测'] for n in (2,3,4)],common='对比',counter='相反'),dict(model=m)
        return dict(check='先核对',missing='缺记录',refs=['C1']),dict(model=m)
    with patch.dict(os.environ,QC_ALLOW_AI='1',OPC_KEY='dummy',OPC_URL=s.MAIN,QC_ADVANCED='1'),patch.object(server,'gateway',side_effect=fake):
        s.calls.clear()
        assert post(1).status_code==post(consent=False).status_code==403
        assert post(rows=[['1.111','1.110','1.115']]).status_code==400
        assert seq(rows=[['1.000','2.000','1.001']])[-1]['step']=='hold' and not s.calls
        rec=seq(advanced=True)
        assert [x['step'] for x in rec]==['start','compute','inspect','engineer','writer','review','ready']
        assert rec[-2]['traces'][0]['model']=='M'
        assert all('已放行' not in x for x in rec[-1]['result']['draft'])
        assert rec[-1]['result']['draft'][0].startswith('建议检验员')
        with patch.object(server,'gateway',side_effect=TimeoutError('private')):
            event=seq()[-1];assert event['step']=='hold' and 'private' not in str(event)
    for path in ['order.html','steel6-0.jpg','steel6.js','sample6.json','trace6.json','panel6.js']:
        with cl.get('/studio/'+path,base_url=base) as response:assert response.status_code==200,path
    retested=load('check6.json')
    assert len(retested)==26 and len({o['index'] for o in retested})==26
    assert sorted(o['index'] for o in retested if any(e['step']=='incomplete' for e in o['events']))==[51,103,118]
    for o in retested:
        item=o['events'][-1]
        assert item['step']=='ready'
        assert sorted(x[0] for x in item['result']['tests'])==oracle(o['input'])[2]
    def fail_twice(m,p,lim,img=None):
        if '作为工程师' in p:return dict(tests=[],common='假设',counter='需复核'),dict(model=m)
        return fake(m,p,lim,img)
    part=[]
    try:
        for step in order_events(parse_order(trials[6]['input']|dict(consent=True,mode='order')),fail_twice):part.append(step['step'])
    except Stop:pass
    assert part==['compute','inspect','incomplete']
    assert [score_orders(load('fresh6.json'),True)[k]['joint'] for k in 'AD']==[100,118]
    from replay6 import secondary
    assert secondary(trials,load('jury6.json'))['valid']==85
    from review6 import evaluate,examples
    from unseen6 import rescore,paraphrases
    reports=load('review6.json')
    assert reports['cases']==list(examples())
    assert [evaluate(reports[k])['exact'] for k in 'MD']==[82,309]
    later=load('unseen6.json')
    assert later['cases']==list(paraphrases())
    assert [rescore(later,k)['exact'] for k in 'DQ']==[158,152]
    assert len(load('observations6.json'))==7
    for entry in load('evidence6.json')['panels']:
        assert (docs/entry['link']).is_file()
    print('v6 OK: routes, consent, risk routing, tolerance, 100 paired orders, 726 photos, 504 glare and 500 layout cases')
if __name__=='__main__':main()
