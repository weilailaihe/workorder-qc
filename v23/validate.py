"""Reproduce the frozen result without internet, account, billing, or private training data."""
from sealing import *
from prompts import engine,direct,parse
from factory import reference,event,order
from guard import examine,unpack
import statistics,random
from collections import defaultdict,Counter
def measures(t,p):
 n=len(t);k=sum(a==b for a,b in zip(t,p));neg=t.count('查');c=t.count('齐')
 return dict(n=n,correct=k,accuracy=round(k/n,7),danger=sum(a!='齐'and b=='齐'for a,b in zip(t,p)),nonPositive=n-c,extraCheck=sum(a!='查'and b=='查'for a,b in zip(t,p)),clear=n-neg,invalid=sum(b not in ['齐','缺','查']for b in p),matrix=dict(Counter(a+(b or '?')for a,b in zip(t,p))))
def paired(t,p,q,groups):
 r=random.Random(532009);block=defaultdict(list)
 for a,x,y,g in zip(t,p,q,groups):
    block[g].append(int(x==a)-int(y==a))
 cells=[(sum(ga),len(ga)) for ga in block.values()]
 values=[]
 for _ in range(10000):
    sample=r.choices(cells,k=len(cells))
    values.append(sum(z for z,n in sample)/sum(n for z,n in sample))
 values.sort()
 return dict(clusters=len(cells),lower=round(values[249],7),upper=round(values[9749],7),diff=round(sum(sum(x)for x in block.values())/len(t),7),won=sum(x==a!=y for a,x,y in zip(t,p,q)),lost=sum(x!=a==y for a,x,y in zip(t,p,q)))
def stats(answers,preds):
 truth=[a['y']for a in answers];online=[p['code'][2]for p in preds];direct=[p['direct']for p in preds];offline=[p['local'][2]for p in preds]
 # Collapse program and rewrite of the same underlying pattern into a single cluster.
 groups=[a['group'].split('-',1)[1] for a in answers]
 metrics={name:measures(truth,p)for name,p in [('direct',direct),('online',online),('offline',offline)]}
 metrics['optionalReview']=measures(truth,[p['optional'][2]for p in preds])
 metrics['paired']=paired(truth,online,direct,groups)
 metrics['exact']=sum(p['local'][:2]==p['code'][:2]==a['numbers']and p['line']==a['line']and p['hits']==a['hits']and not p['unknown']and sorted(p['batches'])==a['batches']and p['parts']==a['parts']for a,p in zip(answers,preds))
 metrics['all']=sum(p['code']==a['numbers']+[a['y']]and p['line']==a['line']and p['hits']==a['hits']and sorted(p['batches'])==a['batches']and p['parts']==a['parts']for a,p in zip(answers,preds))
 metrics['assistedErrors']=[i for i,(a,b)in enumerate(zip(truth,online))if a!=b]
 metrics['families']={g:measures([a for a,z in zip(truth,groups)if z==g],[y for y,z in zip(online,groups) if z==g]) for g in sorted(set(groups))}
 return metrics
def run(publish=False):
 assert __debug__
 freeze=verified();lock=get(F/'lock.json')
 assert freeze['previous']==fingerprint(H/'second/proof/opened.json')
 shift_lock=get(F/'shift-lock.json');assert shift_lock['seal']==lock['seal'];unlock('shift-attempts',shift_lock['attempts'])
 assert lock['seal']==fingerprint(F/'seal.json')
 seal=get(F/'seal.json');assert seal['freeze']==fingerprint(F/'freeze.json')
 receipts=unlock('receipts',lock['receipts']);preds=unlock('predictions',lock['predictions'])
 qs=unlock('questions',seal['questions']);auth=unlock('authoring',seal['authoring'])
 if publish:
    assert not (F/'answers.json').exists()
    src=H/'private/exam/answers.json';assert fingerprint(src)==seal['answers']
    commit('answers',get(src))
 ans=unlock('answers',seal['answers'])
 assert len(qs)==len(ans)==len(preds)==4800
 assert len(set(o['id']for o in qs))==4800
 cells=Counter((x['origin'],x['kind'],x['y'])for x in ans)
 assert len(cells)==24 and set(cells.values())=={200}
 signatures=set();tally={'main':set(),'counter':set()}
 for record in receipts:
    ix=record['indices'];kind=record['kind'];main=kind=='main'
    assert not tally[kind].intersection(ix)and len(set(ix))==len(ix)
    tally[kind].update(ix)
    rows=[core(qs[i],preds[i]['line'])for i in ix]
    assert record['input']==hashdata([[i,r]for i,r in zip(ix,rows)])
    prompt=direct(rows)if main else examine(rows)
    receipt=record['receipt'];digest=hashlib.sha256(prompt.encode()).hexdigest()[:32]
    assert receipt['code']=='ok'and receipt['digest']==digest and digest not in signatures
    signatures.add(digest)
    fee=(receipt['input']-receipt['cached'])*1.1+receipt['cached']*.02+receipt['output']*4.4
    assert abs(receipt['fee']-fee/1e6)<1e-9
    parsed=parse(record['response'],len(rows)) if main else [unpack(a,row[1])for a,row in zip(array(record['response'],len(rows)),rows)]
    assert record['results']==parsed==[preds[i]['direct'if main else'review']for i in ix]
 assert tally['main']==set(range(4800))
 assert tally['counter']=={i for i,x in enumerate(preds)if x['direct']=='齐'and x['counter']and not x['forced']}
 fresh=engine([dict(order=o,answer=p['direct'],review=p['review'])for o,p in zip(qs,preds)])
 for i,(q,a,x,p) in enumerate(zip(qs,ans,fresh,preds)):
    assert not x['approved'] and all(x[k]==p[k]for k in x if k not in ['ms','score'])
    orig=event(a['kind'],a['y'],a['seed'],a['origin'])
    assert all(a[k]==v for k,v in orig.items())
    assert all(a[k]==v for k,v in reference(q).items())
    t=q['notes'][a['line']-1]['text']
    assert q==order(i,a,t)
    if a['origin']=='program':assert t==a['product']+'，'+a['fact']+'。'
 import bind_training,audit_generation
 bind_training.check();audit_generation.check()
 z=stats(ans,preds)
 z['measurementCount']=sum(len(q['rows'])for q in qs)
 z['uniqueTexts']=len({(q['kind'],q['notes'][a['line']-1]['text'])for q,a in zip(qs,ans)})
 z['receiptCount']=len(receipts);z['reviewed']=len(tally['counter'])
 z['fee']=round(sum(x['receipt']['fee']for x in receipts),7)
 z['invalidReceipts']=sum(y==None for x in receipts for y in x['results'])
 z['timing']={'msMedian':statistics.median(p['ms']for p in preds),'msP95':sorted(p['ms']for p in preds)[4559],'batchMedianSeconds':statistics.median(x['receipt']['seconds']for x in receipts if x['kind']=='main')}
 z['splits']={}
 for f,keys in [('origin',['program','rewrite']),('kind',range(4))]:
    for key in keys:
        sub=[i for i,a in enumerate(ans)if a[f]==key]
        part=stats([ans[i]for i in sub],[preds[i]for i in sub])
        z['splits'][str(key)]={k:v for k,v in part.items()if k not in ['families','assistedErrors']}
 z['gates']=dict(local=z['offline']['accuracy']>=.80,excess=z['offline']['extraCheck']<=.2*z['offline']['clear'],deterministic=z['exact']==4800,invalid=z['invalidReceipts']<=.005*4800,danger=z['online']['danger']<=z['direct']['danger'],paired=z['paired']['lower']>=-.01)
 if publish:commit('score',z);commit('opened',dict(t=now(),lock=fingerprint(F/'lock.json'),secondary=fingerprint(F/'shift-lock.json'),score=fingerprint(F/'score.json')))
 else:
    assert z==get(F/'score.json');audit=get(F/'opened.json')
    assert audit['secondary']==fingerprint(F/'shift-lock.json') and audit['lock']==fingerprint(F/'lock.json') and audit['score']==fingerprint(F/'score.json')
    assert freeze['t']<=seal['t']<=lock['t']<=audit['t']
 print(compact({k:v for k,v in z.items()if k not in ('families','splits','assistedErrors')}))
 return z
if __name__=='__main__':run()
