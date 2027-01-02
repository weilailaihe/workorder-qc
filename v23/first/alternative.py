"""C: same JSON, spreadsheet handoff and per-order DeepSeek suggestions.
No application imports. A whole-item reset is deliberately simple and conservative.
Run python alternative.py before.json snapshot.json after.json output.csv [single.json]
"""
import sys,json,csv,io,time,copy
from baseline import load,key,run,safe
from collections import defaultdict,Counter
from pathlib import Path
def group(d):
    facts=defaultdict(list)
    for table in ['stock','ship','return','repair','sign']:
        for x in d[table]:facts[key(x)].append([table,x])
    for r in d['doc']['rows']:
        facts[key(r)].append(['reading',r])
    for n in d['doc']['notes']:facts[key(n)].append(['note',n])
    return facts
def delta(a,prior,b):
    old,new=group(a),group(b)
    same=a['alarms']==b['alarms'] and a['doc']['rev']==b['doc']['rev'] and a['doc']['id']==b['doc']['id']
    where,part,jobs,_=run(b);nextids=set(where['ids']);before=set(t['id']for t in prior)
    saved={(t['lot'],t['part'],t['role']):t for t in prior}
    output=[];changed=set()
    for l,p,place,k,_owner,_due,_status in jobs:
        t=saved.get((l,p,k))
        uid=key(dict(lot=l,part=p));stable=same and t and old[uid]==new[uid]
        row=dict(lot=l,part=p,id=uid,place=place,role=k,status='待处理',owner='',due='',ref='')
        if t:
            for f in ('owner','due'):row[f]=t[f]
            if stable:row.update(status=t['status'],ref=t['ref'])
            else:
                changed.add(uid)
                if t['status']=='已补证':row.update(status='重开')
        output.append(row)
    return dict(tasks=output,changed=sorted(changed),added=sorted(nextids-before),removed=sorted(before-nextids),unknown=where['unknown'],missing=where['missing'])
def score(rec):
    rows=sorted(rec,key=lambda v:v['i']);assert len(rows)==108 and [i['i']for i in rows]==list(range(108))
    preds=[]
    for x in rows:
        try:
            arr=json.loads(x['response']);s=arr[0]if isinstance(arr,list)and len(arr)==1 and arr[0]in ['齐','缺','查']else None
        except ValueError:s=None
        preds.append(s)
    return dict(n=len(rows),correct=sum(t==x['y']for t,x in zip(preds,rows)),danger=sum(t=='齐'and x['y']!='齐'for t,x in zip(preds,rows)),fee=round(sum(x['receipt']['fee']for x in rows),7))
if __name__=='__main__':
    prev,prior,after,destination=sys.argv[1:5];src=load(prev);tasks=load(prior);now=load(after)
    start=time.perf_counter();z=delta(src,tasks,now);elapsed=(time.perf_counter()-start)*1000
    out=io.StringIO();w=csv.writer(out);fields='lot part role place owner due ref status'.split();w.writerow(fields)
    for t in z['tasks']:w.writerow([safe(t[k])for k in fields])
    Path(destination).write_text(out.getvalue(),encoding='utf-8-sig',newline='')
    print(len(z['tasks']),Counter(x['status']for x in z['tasks']),len(z['changed']),'ms',round(elapsed,3))
    if len(sys.argv)>5:print(score(load(sys.argv[5])))
