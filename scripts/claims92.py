"""External public wording probes, local labels. No requests."""
from pathlib import Path
from collections import Counter
import sys,json
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'app'))
import review91,review92,claims92
def fixtures():
    for j,s in enumerate(json.loads((R/'docs/claims92.json').read_bytes()),1):
        a,b,c,d=s['alternatives']
        for i,(n,line,want) in enumerate([(4,s['cause']+'，出现偏差。',True),(4,a,True),(5,b,True),(4,c,False),(8,d,False),(5,'建议'+s['action']+'，处置待核。',False)]):
            yield [j,i+1,n,line,want]
def run():
    runs=[]
    for j,k,n,line,want in fixtures():
        draft=['待核实。']*8;draft[n-1]=line
        rows=[['20.005','20.045','20.004']]
        runs.append(dict(source=j,case=k,section=n,line=line,expected=want,old=sorted(review91.review(rows,draft)),updated=sorted(review92.review(rows,draft))))
    for key in ['old','updated']:
        counts=Counter('漏报' if v['expected'] and v['section'] not in v[key] else '误报' if not v['expected'] and v[key] else '一致' for v in runs)
        print(key,dict(counts))
        if key=='updated':print([(v['line'],v[key]) for v in runs if bool(v[key])!=v['expected']])
    after=[v for v in runs if bool(claims92.review([['20.005','20.045','20.004']],['待核实。']*(v['section']-1)+[v['line']]+['待核实。']*(8-v['section'])))!=v['expected']]
    print('remaining',len(after))
    assert not after
    return runs
if __name__=='__main__':
    path=R/'docs/claimResults92.json'
    out=run()
    if '--write' in sys.argv:
        with path.open('x',encoding='utf8') as f:json.dump(out,f,ensure_ascii=False,indent=1)
    else:assert out==json.loads(path.read_bytes())
