import os,json,sys,unittest.mock as m,tempfile,zipfile,sqlite3
from pathlib import Path
import audit_report
from contextlib import closing
os.environ.update(QC_TRIAL_LOCAL='1')
import app,engineer,gateways,challenge,blind
def read(f):return json.loads(Path(f).read_text(encoding='utf-8-sig'))
def done(v,s):
    assert v,s
    print('PASS',s)
ledger,errors=audit_report.ledger()
done(len(ledger)==177 and len(errors)==32 and len([r for r in errors if r[1]!=r[3]])==3,'ledger, unique trace suffixes, token fees and routing errors')
done(Path('audit.html').read_text(encoding='utf8')==Path('audit.tpl').read_text(encoding='utf-8-sig').replace('DATA_JSON',json.dumps([ledger,errors],ensure_ascii=False).replace('<',r'\u003c')),'offline evidence page matches logs')
demo=read('demo-ai.json')
assert len(demo['advice'])==2
for t in demo['advice']:
    done(t['trace']['http']==200 and all(t['data'][k] for k in engineer.fields) and set(t['data']['refs'])<={'S04','S07'},'8D full structured response '+t['trace']['request_id'])
ss=blind.select();hh=blind.logs('holdout-main.jsonl')
done([a['id'] for a in ss]==[a['id'] for a in hh] and all(d['y']==v['y'] and d['http']==200 and d['label']!='无法判断' and d['pred']==d['y'] for d,v in zip(hh,ss)),'30 fresh API inputs, 29 positives / 1 negative')
allr=blind.logs('external-route.jsonl')
rows=[x for b in allr for x in b['rows']]
done(len(set(x['id'] for x in rows))==32 and [sum(x['expected']==x[k] for x in rows) for k in ['baseline','ai']]==[17,29],'32 external campaigns, 17 / 29')
if Path('recall-source.zip').exists():
    import hashlib
    orig=challenge.select()
    done(len(orig)==len(rows) and all(a['id']==b['id'] and a['expected']==b['expected'] and hashlib.sha256(a['text'].encode()).hexdigest()==b['text_digest'] for a,b in zip(orig,rows)),'Official campaign IDs, labels and text digests')
allcalls=[d for n in ['field','review','camera','ref','control','holdout'] for d in blind.logs(n+'-main.jsonl')]+[d['trace'] for d in allr+demo['advice']]+read('platform-main.json')['records']
done(len(allcalls)==177 and sum(a['usage']['total_tokens'] for a in allcalls)==60357 and all(a['model']=='deepseek-v4.1-flash-1017' and len(a['request_id'])==6 for a in allcalls),'177 main responses, 60357 tokens, IDs truncated')
with tempfile.TemporaryDirectory() as td,m.patch.dict(app.app.config,DB=td+'/test.db',SERVER_NAME='127.0.0.1:5189',TESTING=True),m.patch('requests.post',side_effect=AssertionError('outgoing network')):
 c=app.app.test_client()
 def send(url,**kw):return c.post(url,data=kw,headers={'X-QC':'1'})
 d=send('/api',note=demo['note'],demo='on').json;url='/api/'+str(d['id'])
 assert not c.get('/api').json['ready']
 if Path('replay.html').exists():done(all(c.get(p).status_code==200 for p in ['/','/desk','/replay','/examples','/audit']+['/assets/frame%02d.png'%i for i in range(1,11)]),'replay + dashboard + offline entry')
 related=c.get(url+'/related',query_string={'q':'料框搬运后蹭伤了'}).json
 done(related[0]['id']=='S01','synonym search across disjoint expressions')
 other=send('/api',note=demo['note']).json
 done(not c.get('/api/'+str(other['id'])+'/related').json,'isolated private library')
 done(send(url+'/advisor',question='test').status_code==400,'review preview required')
 def ask(q,idx):
    preview=send(url+'/advisor',question=q,preview=1).json
    assert 'raw' not in preview['material']
    if idx:assert len(preview['material']['previous'])==1
    with m.patch('engineer.call',return_value=(demo['advice'][idx]['data'],demo['advice'][idx]['trace'])):
        return send(url+'/advisor',question=q,consent='yes',previewed=preview['ticket'])
 p=send(url+'/advisor',question='选项一',preview=1).json
 done(send(url+'/advisor',question='选项二',consent='yes',previewed=p['ticket']).status_code==400,'reconfirmation after input changes')
 with m.patch('engineer.call',return_value=(demo['advice'][0]['data']|{'D8':'同意放行'},{})):
    done(send(url+'/advisor',question='选项一',consent='yes',previewed=p['ticket']).status_code==502,'reject model release instruction')
 x=ask(demo['advice'][0]['question'],0).json;y=ask(demo['advice'][1]['question'],1).json
 done(len(y['advice'])==2 and not y['done'] and '超出 0.03' in y['advice'][1]['data']['D2'],'two turns; D2 pinned to local measurement')
 with m.patch('engineer.call',return_value=(demo['advice'][0]['data']|{'refs':['F99']},{})):
    try:engineer.generate({'cases':[]})
    except ValueError:pass
    else:raise AssertionError()
 done('advice' not in send(url+'/review',who='演示人员',kind='尺寸偏差',why='复测记录已提交').json,'review invalidates prior suggestions; unknown citation rejected')
 task=dict(owner='计量组',due='2027-01-06',done='on')
 denied=send(url,**task)
 done(denied.status_code==400,'missing evidence blocked')
 completed=send(url,**task,proof='模拟记录 R-06，已复测并核对原始记录').json
 done(completed['done'] and send(url+'/advisor',preview=1).status_code==409,'verified demo closed; archived advice frozen')
 done(send('/route-text',text='X'*30,consent='yes').status_code==400,'no network offline')
 with m.patch.dict(os.environ,QC_TRIAL_LOCAL='0',OPC_URL='https://sandbox.opencsg.com/v1/chat/completions',OPC_KEY='test',QC_COMMUNITY_KEY='test',QC_COMMUNITY_URL='https://sandbox.opencsg.com/v1/chat/completions'):
    assert not gateways.access()
    os.environ['QC_COMMUNITY_KEY']='separate'
    assert gateways.access()=='separate'
    os.environ['OPC_URL']=os.environ['QC_COMMUNITY_URL']='https://invalid.example/v1/chat/completions'
    done(not gateways.access(),'isolated community credentials; never reuse main key')

