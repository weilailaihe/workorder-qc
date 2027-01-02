"""Independent script baseline. Python stdlib; no application imports or predictions required."""
from decimal import Decimal as D
from collections import Counter,defaultdict
from pathlib import Path
import sys,json,time,csv,io
def load(p):return json.loads(Path(p).read_bytes())
def key(x):return json.dumps([x['lot'].strip(),x['part'].strip()],ensure_ascii=False,separators=(',',':'))
def relation(data):
    rr=data['doc']['rows'];a=data['alarms'];freq=Counter(r['source'].strip()for r in rr)
    hits=set();unclear=set();bad=set();ids=set();parts=set()
    for i,r in enumerate(rr,1):
        lot,part=json.loads(key(r));g=r['gauge'].strip();t=r['time']
        if not (lot and part):bad.add(i)
        else:parts.add(key(r))
        for w in a:
            if g and g!=w['gauge']:continue
            if t!=None and (t>w['to']or t<w['from']):continue
            (hits if i not in bad and g and t!=None and r.get('station')else unclear).add(i)
        if i in bad:continue
        if i in hits or i in unclear or any_count(r,freq):ids.add(key(r))
    return dict(hits=sorted(hits),unknown=sorted(unclear),missing=sorted(bad),ids=sorted(ids),excluded=sorted(parts-ids))
def any_count(r,freq):
    f=lambda n,u:D(str(n))*D({'mm':1000,'μm':1,'um':1,'in':25400}[u])
    try:
        lo,hi,v,c,p=[f(r[n],r['unit'])for n in ['min','max','value','copy','report']]
        e=f(r['event'],r.get('eventUnit',r['unit']))
        if r.get('repeat')not in [None,'']and not lo<f(r['repeat'],r.get('repeatUnit',r['unit']))<hi:return True
        return not(r['cal']and r['independent'] and r['source'] and r['point'] and freq[r['source']]==1 and v==c==p==e and lo<e<hi and all(x%1==0 for x in [lo,hi,v,e]))
    except Exception:return True
def flow(data,keys):
    events=defaultdict(list)
    for file in ['stock','ship','return','repair']:
        for row in data[file]:events[key(row)].append(row)
    rows=[]
    for k in sorted(keys):
        sel=events[k];n=max([x['seq']for x in sel],default=-1);now=[x for x in sel if x['seq']==n]
        place=now[0]['state']if len(now)==1 and all(x['qty']==1 for x in sel)else '去向不明'
        rows.append([k,place])
    return rows
def run(d):
    t=time.perf_counter()
    where=relation(d);parts=flow(d,where['ids'])
    jobs=[[l,p,z,role,'','','待核']for k,z in parts for l,p in [json.loads(k)]for role in ['检验','仓库','工艺','主管']]
    return where,parts,jobs,round((time.perf_counter()-t)*1000,2)
def safe(x):return "'"+x if str(x).lstrip().startswith(('=','+','-','@'))else x
if __name__=='__main__':
 if len(sys.argv)>1:
    w,parts,jobs,ms=run(load(sys.argv[1]))
    output=io.StringIO();out=csv.writer(output)
    out.writerow(['批次','工件','去向','岗位','责任人','期限','状态'])
    for row in jobs:out.writerow(map(safe,row))
    Path(sys.argv[2]).write_text(output.getvalue(),encoding='utf-8-sig',newline='')
    print(len(parts),len(jobs),ms);sys.exit()
 P=Path(__file__).resolve().parent/'private'
 a=load(P/'actualSmall.json');b=load(P/'actualBig.json')
 small,parts,jobs,ms=run(load(P/'baseline.json'))
 assert small['hits']==a['hits']and sorted(a['parts'])==parts and len(jobs)==168
 big,_,_,mb=run(load(P/'pressure.json'))
 for k in big:
    assert sorted(b[k])==big[k],(k,len(set(b[k])^set(big[k])))
 result=dict(large={k:len(val)for k,val in big.items()},symmetricDifference=0,locations=dict(Counter(z for k,z in parts)),smallRefs=len(jobs),automationMs=[ms,mb],productMs=[a['small'],b['large']])
 print(result);(P/'matched.json').write_text(json.dumps(result,ensure_ascii=False),'utf8')
