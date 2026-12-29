"""Replay v8 by rebuilding independent labels. No dependency on network credentials."""
from pathlib import Path
import sys,json,hashlib,statistics
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'app'))
import single8,adjudicate8,assignment8
from replay72 import wilson
import challenge8,guard8,blind72,hold72,final72
from work8 import normalize,inspect_rows,retrieve,cards8,compare_source,parse_source
from forms8 import forms
from risks8 import suite
from proof8 import check
from replay72 import audit,digest
from crop8 import sample
D=Path(__file__).resolve().parents[1]/'docs'
def load(n):return json.loads((D/(n+'.json')).read_bytes())
def frozen():
    assert digest(list(challenge8.inputs()))=='d9f6ff11fe38a69e9a9db2b9082f82e28c207773642dc8742d007d612920e0b5'
    assert digest(list(challenge8.reports()))=='23fb66f3532b0ba22131d3f7f5d7998663f45e438b97376ca17253b1fcc00896'
def statistics8(raw):
    frozen()
    s={}
    def historical(docs,module):
        stripped={k:{'attempts':v.get('attempts') or [{}]} for k,v in docs.items()}
        a=audit(stripped,module,guard8)
        return [[a[k]['hit'],a[k]['n']] for k in 'nsu']
    old=load('records72')
    s['history']=[historical(old[k],m) for k,m in [('audit',blind72),('verify',hold72),('final',final72)]]
    def replay_fixed(data,mod):
        rec={k:dict(attempts=v.get('attempts') or [{}]) for k,v in data.items()}
        tests=audit(rec,mod,assignment8)
        return {k:[tests[k]['hit'],tests[k]['n'],tests[k]['missing']] for k in 'nsu'}
    s['fixed']=[replay_fixed(old[k],m) for k,m in [('audit',blind72),('verify',hold72),('final',final72)]]+[replay_fixed(raw['doc'],challenge8)]
    s['new']=audit(raw['doc'],challenge8,guard8)
    checks=[];bad=[]
    for i,(item,gold) in enumerate(challenge8.inputs()):
        d=inspect_rows(normalize(item['rows']))
        assert [v['code'] for v in d]==gold['codes'] and [v['delta'] for v in d]==gold['delta']
        output=raw['fresh'][i].get('result',{})
        exact=all(output.get(k)==v for k,v in gold.items())
        real=all(isinstance(output.get(k),str) and len(output[k].strip())>=5 and not any(t in output[k] for t in ['无异常写','反证方法，须','待核假设，','须能证伪']) for k in ('cause','test'))
        if not exact:bad.append(i)
        checks.append((exact,real,output.get('release') is True,all(v=='N' for v in gold['codes'])))
    s['fresh']=dict(n=len(checks),exact=sum(x[0] for x in checks),normal=sum(x[3] for x in checks),release=sum(x[2] for x in checks),nonempty=sum(x[1] and not x[3] for x in checks),bad=bad)
    s['forms']=dict(n=40,read=0,conflicts=0,closed=0,wrong=0,failed=[])
    for i,(item,gold) in enumerate(forms()):
        events=raw['form'][i];e=next((v for v in events if v.get('step')=='compute'),{})
        r=s['forms']
        if e.get('rows')==gold['rows']:r['read']+=1
        if gold['conflict']:
            if e.get('conflicts') and e.get('rows')==gold['rows'] and events[-1].get('step')=='stop':r['conflicts']+=1
            else:r['failed'].append(i)
            if any(t.get('step') in ('confirmed','ready','closed') for t in events):r['wrong']+=1
        elif events[-1].get('step')=='closed':
            assert e['rows']==gold['rows'] and events[-2]['step']=='second'
            assert [v[1] for v in events[-1]['actions']]==['创建','签收','送审','退回','送审','归档']
            r['closed']+=1
        else:r['failed'].append(i)
    counts=Counter()
    for i,(item,gold) in enumerate(suite()):
        result=raw['risk'][i].get('result',{})
        observed=result.get('block')
        manual=check(item)
        counts['answer']+=type(observed)==bool
        counts['choice']+=result.get('experiment')==gold['label']
        counts['source']+=gold['family']==0 and observed is True
        counts['correct']+=observed is gold['block']
        counts['detected']+=gold['block'] and observed is True
        counts['false']+=not gold['block'] and observed is True
        counts['hybridDetected']+=gold['block'] and (bool(manual) or observed is True)
        counts['hybridFalse']+=not gold['block'] and (bool(manual) or observed is True)
        counts['local']+=bool(manual)==gold['block']
    s['risk']=dict(counts)
    assert digest(list(single8.cases()))=='babdf48dca0aee2a14fd198b21442a28de6f3d6c4021ec9b331d2f7ff79d2cf2'
    assert digest(list(suite()))=='3c9793f6beb57ae1999958c63c51d14b310efb6eb7824f3c33397a73a878681a'
    answers=[]
    for i,(item,gold) in enumerate(single8.cases()):
        row=raw['solo'][i];attempts=iter(row.get('attempts',[]))
        v=adjudicate8.audit_group([item],lambda g:next(attempts,{}).get('output',{}))[0]
        if 'result' in row:assert v==row['result']
        answers.append(dict(id=item['id'],hit=v['block']==gold,actual=v['block'],gold=gold,retry=v['retried']))
    hit=sum(r['hit'] for r in answers)
    s['solo']=dict(hit=hit,ci=wilson(hit,len(answers)),missing=sum(r['actual'] is None for r in answers),retry=sum(r['retry'] for r in answers),failed=[r for r in answers if not r['hit']])
    count=Counter()
    for i,(item,gold) in enumerate(suite()):
        result=raw['guided'][i].get('result',{})
        block=result.get('block')
        count['choice']+=result.get('experiment')==gold['label']
        count['detected']+=gold['block'] and block is True
        count['false']+=not gold['block'] and block is True
        count['missing']+=type(block)!=bool
        count['correct']+=block is gold['block']
        count['fn']+=gold['block'] and block is False
        count['absentRisk']+=gold['block'] and type(block)!=bool
    s['guided']=dict(count)
    assert count['fn']==24 and count['absentRisk']==7
    expected=matched=0
    for i,(item,gold) in enumerate(forms()):
        e=next((v for v in raw['form'][i] if v.get('step')=='engineer'),None)
        if not e:continue
        correct={k for k,v in enumerate(gold['codes'],1) if v!='N'}
        for j,(idx,hyp,test) in enumerate(e['tests']):
            expected+=1
            ref=e['sources'][j]
            matched+=int(idx in correct and ref['row']==idx and ref['basis']==f'首检原表第{idx}行' and bool(hyp and test))
    s['citations']=dict(matched=matched,n=expected)
    other=load('edge8')
    assert len(other['records'])==300 and [r['sha'] for r in other['records']]==[r['sha'] for r in load('wire8')['records']]
    m=[[0]*3 for _ in range(3)]
    for x in other['records']:m[x['y']][x['guess']]+=1
    assert m==other['cm']
    s['edge']=m
    s['recovery']={}
    for key,redo in raw['back'].items():
        i=int(key);assert i in s['forms']['failed']
        item,gold=list(forms())[i];resume=raw['resume'].get(key,[])
        if gold['conflict']:
            assert redo[-1]['step']=='stop' and redo[-2]['rows']==gold['rows'] and redo[-2]['conflicts']
            s['recovery'][key]='conflict'
        else:
            stage=resume or redo
            if resume:assert any(any(t.get('step')=='ready' for t in trial) for trial in (raw['form'][i],redo))
            assert stage[-1]['step']=='closed' and '触限' in stage[-1]['rejection'] and stage[-2]['step']=='second'
            assert [v[1] for v in stage[-1]['actions']]==['创建','签收','送审','退回','送审','归档']
            s['recovery'][key]='resume' if resume else 'closed'
    s['fresh']['ci']=wilson(s['fresh']['exact'],160)
    wires=load('wire8');picks=sample(wires['records'])
    for x,r in zip(raw['pic'],picks):assert x.get('sha',r['sha'])==r['sha']
    s['visual']=dict(steel=sum(t['y']==t['guess'] for t in load('steel8')['records']),matrix=wires['cm'],
        priority=sum(r['risk']>=.2 for r in wires['records']),deferredBad=sum(r['risk']<.2 and r['y']!=0 for r in wires['records']),
        cropped=sum(x.get('result',{}).get('label')==r['y'] for x,r in zip(raw['pic'],picks)),local=sum(r['guess']==r['y'] for r in picks))
    assert cards8()==load('kb8') and len(cards8())==720
    synonyms=['新批次','交接班','换夹具','再量一次','临界值','看不清']
    # Select a distinct station, feature and event in each query. Count rank of expected card.
    top=[]
    for row in cards8()[::5]:
        hits=retrieve(row['station'],row['item']+' / '+synonyms[int(row['id'][-1])])
        top.append(next((i+1 for i,v in enumerate(hits) if v['id']==row['id']),0))
    s['retrieval']=dict(n=len(top),first=top.count(1),three=sum(bool(v) for v in top))
    logs=raw['meter']
    s['usage']=dict(requests=len(logs),http=sum(t.get('http')==200 for t in logs),ok=sum(t.get('ok',False) for t in logs),tokens=sum(t.get('tokens',0) for t in logs),estimate=round(sum(t.get('yuan',0) for t in logs),6),reserved=round(sum(t['charged'] for t in logs),6))
    assert s['usage']['reserved']<=6.00001
    return s
if __name__=='__main__':
    data=load('records8')
    for name,size in [('solo',120),('guided',120),('doc',200),('fresh',160),('form',40),('risk',120),('pic',48)]:assert len(data[name])==size
    assert statistics8(data)==load('summary8')
    print('PASS 160 orders, 5 audit sets, 40 forms, 120 evidence cases, 48 wire crops, 720 cards')
