from score import *
from criterion import pipeline
from decimal import Decimal
import statistics,sys,time,collections
def check(path,b,scope=False):
    lock=get(path/'commit.json');seal=get(path/'prediction-commit.json');pred=get(path/'predictions.json')
    assert seal['time']>lock['time']and hashdata(pred)==seal['prediction']and hashdata(lock)==seal['input']
    f=get(path/'freeze.json');qs=get(path/'questions.json')
    assert lock['freeze']==hashdata(f) and lock['q']==hashdata(qs)and len(qs)==500
    for n,h in f['hash'].items():
        if n.startswith('private/'):continue
        assert hashlib.sha256((H/n).read_bytes()).hexdigest()==h,n
    labels=get(path/'answers.json' if scope else path/'sealed/answers.json')
    assert hashdata(labels)==lock['a']
    y=labels['targets'];assert len(y)==500
    a=score(pred,y);report=path/'score.json'
    if report.exists():
        saved=get(report);assert all(a[k]==saved[k]for k in a)
    else:
        assert not scope;save(report,dict(**a,opened=time.time()))
    d=pred['details']['assist']
    assert len(d)==len(qs)
    num=[];traces=pos=0;agree=0
    for i,(q,c) in enumerate(zip(qs,d)):
        z=q['rows'][0];lo,hi,*vals=[Decimal(z[x])for x in ('min','max','value','copy','report','event')]
        expected=[int(any(x<=lo or x>=hi for x in vals)),int(len(set(vals))>1)]
        num.append(expected)
        assert pred['result']['local'][i][:2]==expected
        if c['pred']:
            assert c['pred']==c['validation']['code']
            if c['pred'][2]=='齐':pos+=1
            n=next(n for n in q['notes']if n['seq']==20)
            assert c['validation']['quote'] and c['validation']['quote'] in n['text']
            traces+=1
        agree+=int(bool(c['pred']and c['pred'][2]==y[i][2]))
    if scope:
        packets=[dict(order=q,cloud=t['claim'],ref=t['ref'])for q,t in zip(qs,d)]
        l=kernel(packets);assert [j['code']for j in l]==pred['result']['local']
        q=pipeline(packets)if b else [t['fused']for t in l]
        assert [t['code']if t['valid']else None for t in q]==pred['result']['assist']
    single=[(i,c)for m,i,n,c in pred['calls']if m=='assist'and n==1]
    times=sorted(sum(c['seconds']for c in cs)for i,cs in single)
    def calc(q):return round(statistics.median(q),4),round(sorted(q)[math.ceil(len(q)*.95)-1],4)
    cost=lambda c:sum(t.get('fee',0)for t in c)
    allcalls=[t for m,i,n,c in pred['calls']if m=='assist' for t in c]
    detail=dict(ms=calc(pred['ms']),seconds=calc(times),interactive=len(times),livegood=sum(int(d[i]['validation']['valid'])for i,c in single),refs=traces,positive=pos,calls=len(allcalls),fee=cost(allcalls),perSingle=sum(cost(cs)for i,cs in single)/len(single),tokens=sum(x['input']+x['output'] for x in allcalls),semantic=agree,discord=[i for i,(base,truth) in enumerate(zip(num,y)) if base!=truth[:2]])
    if not b and path.name=='panel':
        v=path.parent/'short';sup=get(v/'supplement.json');sig=get(v/'seal.json')
        assert sig['hash']==hashdata(sup) and sig['at']<get(report)['opened'] and sig['design']==hashdata(get(v/'design.json'))
        for k,i,chunk in sup:
            assert all(t is None for t in pred['result'][k][i:i+5])
            pred['result'][k][i:i+5]=chunk['pred']
        a['short']=score(pred,y)['table']
    return dict(**a,**detail)
def show(m):
    print('n correct numeric risk defer/clear missing manualOK/manual')
    for k,r in m['all'].items():print(k,*[v for t,v in r.items() if t!='errors'])
    print('100', {k:[v['correct'],v['unsafe'],v['missing']]for k,v in m['table'].items()})
    print({k:v if k!='discord'else len(v)for k,v in m.items()if k not in ('all','table','short')})
if __name__=='__main__':
    for k in sys.argv[1:]:
        assert k in ['panel','confirmation','validation']
        p=H/'private'/k;report=check(p,k=='confirmation');show(report);save(p/'analysis.json',report)