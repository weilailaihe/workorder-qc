"""Stratified comparisons from paired successes. Does not add a new independent blind set."""
from compare23 import *
def interval(d):
    if not d:return None
    rng=Random(6139005)
    x=sorted(sum(rng.choices(d,k=len(d)))/len(d)/6*100 for _ in range(5000))
    return [round(sum(d)/len(d)/6*100,3),round(x[124],3),round(x[4874],3)]
def reconcile(log,result,n=2496):
    db={}
    for row in log:
        i=row['id'].split('-')
        if i[0]=='queue' and int(i[2])==n and row['code']=='ok':
            g,arm=int(i[1]),i[3]
            assert (g,arm)not in db
            db[g,arm]=row
    allrows=result['records']
    # Opportunity to discover position effects without claiming a new score.
    cells=collections.defaultdict(collections.Counter)
    topic=collections.defaultdict(collections.Counter)
    order=collections.defaultdict(list)
    for x in allrows:
        order[x['g']].append(x)
        for arm in ('raw','sorted','mapped'):
            match=x[arm][0]==x['anchor'];correct=match and x[arm][1]==x['y']
            v=dict(total=1,source=int(match),correct=int(correct))
            topic[arm+'-'+TASKS[x['topic']]].update(v)
            if arm!='mapped':cells[arm+'-'+str(1+(x[arm][3]-1)*4//n)].update(v)
    controls=collections.defaultdict(collections.Counter)
    times=collections.defaultdict(list);rows=[]
    for g in sorted(order):
        if any((g,k)not in db for k in ('small','exact')):continue
        assert len(order[g])==6
        for arm in ('raw','sorted','small','exact'):
            text,focus,anchors,docs=prepare(g,n,arm)
            item=db[g,arm];receipt(item,text)
            y=decode(item['body'])or[[None,None]]*6
            assert len(focus)==len(y)==6
            assert all(x['anchor']==a and x['i']==i for a,i,x in zip(anchors,focus,order[g]))
            for j,x in enumerate(order[g]):
                ok=y[j][0]==x['anchor'];correct=ok and y[j][1]==x['y']
                controls[arm].update(dict(total=1,source=int(ok),correct=int(correct),unsafe=int(y[j][1]=='齐' and x['y']!='齐')))
            times[arm].append(item['wall'])
            controls[arm].update(cost=item['fee'],tokens=item['ins']+item['outs'],calls=1)
            rows.append([g,arm,item['tail'],y])
    delta=[];flips=collections.Counter()
    for j in range(0,len(rows),4):
        group=rows[j][0];truth=order[group]
        assert all(group==x[0]for x in rows[j:j+4])
        z=0
        for base,chosen,case in zip(rows[j+1][-1],rows[j+3][-1],truth,strict=True):
            target=[case['anchor'],case['y']]
            z+=(chosen==target)-(base==target)
            flips['both' if chosen==base==target else 'exact_only' if chosen==target else 'sorted_only' if base==target else 'neither']+=1
        delta.append(z)
    for a,ts in times.items():
        controls[a]['median']=round(statistics.median(ts),3)
        controls[a]['p95']=sorted(ts)[math.ceil(.95*len(ts))-1]
        controls[a]['cost']=round(controls[a]['cost'],7)
    intervals={key:interval([g[i]-g[j]for g in result['groups']]) for key,i,j in [('sorted_vs_raw',1,0),('reuse_vs_sorted',2,1)]}
    intervals['exact_vs_sorted']=interval(delta)
    return dict(transitions=dict(flips),topic=topic,positions=cells,controls=controls,intervals=intervals,answers=rows)
if __name__=='__main__':
    p=H/'evidence'
    s=reconcile(get(p/'wide-calls.json'),get(p/'wide.json'))
    assert s==get(p/'cohort.json')
    print(s['controls'],s['intervals'])