"""No answer path. Completes all prediction files before scoring."""
from protocol import *
from meter import run,setup,block,P
from concurrent.futures import ThreadPoolExecutor
import time
R=P/'panel'
def check():
    f=get(R/'freeze.json');m=get(R/'commit.json')
    assert hashdata(f)==m['freeze']
    assert all(hashlib.sha256((H/n).read_bytes()).hexdigest()==h for n,h in f['hash'].items())
    qs=get(R/'questions.json')
    assert hashdata(qs)==m['q'] and len(qs)==m['count']==500
    return qs
def review(z):
    mode,i,n=z;dest=R/(mode+'-'+str(i)+'.json')
    if dest.exists()or block():return
    orders=qs[i:i+n];rows=ls[i:i+n]
    if mode!='assist':
        prompt=baseline(list(zip(orders,rows)),mode)
        raw,rec=run('judge21',prompt,n*32+96)
        out=array(raw,n)
        items=[dict(pred=y) for y in out]
        receipts=[rec]
    else:
        bodies=[core(o,l['line']) for o,l in zip(orders,rows)]
        raw,rec=run('live21' if n==1 else 'judge21',evidence(bodies),128+n*90)
        out=array(raw,n)
        receipts=[rec]
        counter=[j for j,a in enumerate(out)if needs(orders[j],rows[j],a)]
        refs=[None]*n
        if counter:
            raw2,rec2=run('live21'if n==1 else 'judge21',rebut([bodies[j]for j in counter]),128+len(counter)*80)
            for j,b in zip(counter,array(raw2,len(counter))):refs[j]=b
            receipts.append(rec2)
        final=kernel([dict(order=o,cloud=y,ref=b)for o,y,b in zip(orders,out,refs)])
        items=[dict(pred=r['fused']['code'] if r['fused']['valid']else None,claim=x,ref=b,validation=r['fused'])for r,x,b in zip(final,out,refs)]
    if any(a['code']=='not-sent' for a in receipts):return
    save(dest,dict(receipts=receipts,items=items))
    print(mode,i,n,rec['code'],sum(x['pred']is not None for x in items),flush=True)
if __name__=='__main__':
    if (R/'prediction-commit.json').exists():raise SystemExit('sealed')
    qs=check();ls=kernel([dict(order=o) for o in qs])
    schedule=[('assist',i,1 if i<30 else 10)for i in list(range(30))+list(range(30,500,10))]
    for i in range(0,100,10):
        for m in ('direct','optimized','candidate'):schedule.append((m,i,10))
    setup()
    with ThreadPoolExecutor(4)as pool:list(pool.map(review,schedule))
    if block():raise SystemExit('health stop')
    results={'local':[l['code']for l in ls],'excel':[[*l['code'][:2],'查']for l in ls]}
    details={};receipts=[]
    for mode,i,n in schedule:
        f=get(R/(mode+'-'+str(i)+'.json'))
        results.setdefault(mode,[]).extend(t['pred']for t in f['items'])
        details.setdefault(mode,[]).extend(f['items'])
        receipts.append([mode,i,n,f['receipts']])
    assert len(results['assist'])==500
    obj=dict(result=results,details=details,calls=receipts,ms=[l['ms'] for l in ls])
    save(R/'predictions.json',obj)
    save(R/'prediction-commit.json',dict(time=time.time(),prediction=hashdata(obj),input=hashdata(get(R/'commit.json'))))
