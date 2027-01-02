"""Replay a prespecified matched set of one-ticket and multi-record profiles."""
from shift import *
from validate import measures,paired
import statistics
def check(publish=False):
 verified()
 lock=get(F/'shift-lock.json')
 assert fingerprint(F/'seal.json')==lock['seal']
 assert lock['t']<=get(F/'opened.json')['t']
 items=unlock('shift-attempts',lock['attempts']);qs=get(F/'questions.json');ans=get(F/'answers.json');ps=get(F/'predictions.json')
 assert [(j['i'],j['m'])for j in items]==tasks(qs)
 out={}
 for m in ['single','16','256']:
    truth=[];assigned=[];match=[];elapsed=[];cost=[];responses=[];rows=[];batch=[];ix=[];valid=[]
    for s in items:
        if s['m']!=m:continue
        i=s['i'];ix.append(i);a=ans[i]
        y=a['y'];truth.append(y);batch.append(ps[i]['code'][2])
        p,anchor=make(qs,i,m,ps[i]['line'])
        receipt=s['receipt']
        assert receipt['code']=='ok'and receipt['digest']==hashlib.sha256(p.encode()).hexdigest()[:32]
        elapsed.append(receipt['seconds']);cost.append(receipt['fee'])
        origin,label=decoded(s['response'],m)
        if m!='single':
            assert origin is None or isinstance(origin,str)
            valid.append(label is not None)
            z,_,key=records(qs,i,int(m),ps[i]['line'])
            note=qs[i]['notes'][a['line']-1]
            def doc(r):
                return dict(source=r[0],lot=r[1],station=r[2],part=r[3],rev=r[4],seq=r[5],text=r[6],form='原件',role=note['role'])
            q=dict(qs[i],notes=[doc(r)for r in z])
            rows.append(dict(order=q,answer=None))
            match.append(anchor==origin)
            assigned.append(label if anchor==origin else None)
        else:assigned.append(label)
        responses.append(dict(order=qs[i],answer=label))
    u=dict(cost=round(sum(cost),8),median=statistics.median(elapsed),p95=sorted(elapsed)[math.ceil(.95*len(elapsed))-1],direct=measures(truth,assigned))
    if m=='single':
        live=[x['code'][2] for x in engine(responses)]
        u.update(live=measures(truth,live),agreement=sum(x==y for x,y in zip(live,batch)),batch=measures(truth,batch))
        claims=dict(zip(ix,assigned))
    else:
        for i,x in zip(ix,rows):x['answer']=claims[i]
        res=engine(rows);y=[]
        for i,row,z in zip(ix,rows,res):
            q=row['order'];ii=z.get('line')
            ok=bool(ii)and q['notes'][ii-1]['source']==records(qs,i,int(m),ps[i]['line'])[1]
            y.append(z['code'][2] if ok else None)
        u.update(source=sum(match),syntaxValid=sum(valid),indexed=measures(truth,y),indexBindings=len(y)-y.count(None))
    out[m]=u
 if publish:commit('shift-score',out)
 else:assert out==get(F/'shift-score.json')
 print({k:{**{l:m for l,m in x.items()if not isinstance(m,dict)},**{l:m['correct']for l,m in x.items()if isinstance(m,dict)}}for k,x in out.items()})
if __name__=='__main__':check()
