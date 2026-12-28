"""Rebuild anonymized v7 metrics without credentials or network requests."""
import json,sys
from pathlib import Path
from statistics import median
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'app'))
from hold7 import orders,grade
from reports7 import generate
from work7 import cards,search
def data(name):
    return json.loads((root/'docs'/f'{name}7.json').read_bytes())
s=data('summary')
a=data('results')
assert s==a['summary']
assert data('kb')==cards() and len(cards())==360
assert search('阀体铰孔 换批')[0]['station']=='阀体铰孔'
assert len(a['orders'])==240
for typ,key,n,seed in [('new','first',160,72931),('frozen','fixed',80,99291)]:
    cases=[x for x in a['orders'] if x['id'].startswith(typ)]
    assert len(cases)==n
    for i,(x,(c,t)) in enumerate(zip(cases,orders(n,seed))):
        assert x['id']==f'{typ}{i:03}' and x['station']==c['station'] and x['truth']==t
        assert grade(x['first'],t)==x['score']
        if x['retry'] is not None:assert grade(x['retry'],t)[-1]==x['retest']
    assert [sum(x['score'][-1] for x in cases),sum(x['retest'] is not None for x in cases),sum(bool(x['retest']) for x in cases)]==[s[key][k] for k in ['passed','retested','recovered']]
for k,group in a['live'].items():
    assert [sum(x['ready'] for x in group),len(group)]==s['live'][k]
assert s['comparison']==[[sum(x['scores'][i][j] for x in a['comparison']) for j in range(4)] for i in range(5)]
truth={doc['id']:t for doc,t in generate()}
for k,b in s['audit'].items():
    g=[x for x in a['reports'] if x['batch'].startswith(k)]
    assert len(g)==b['n']==len(set(x['id'] for x in g))
    assert all(x['truth']==truth[x['id']] for x in g)
    assert sum(isinstance(x['got'],list) and sorted(x['got'])==x['truth'] for x in g)==b['exact']
v=data('vision')
assert len(set(r['sha'] for r in v['cases']))==len(v['cases'])==634
assert sum(r['y']==r['guess'] for r in v['cases'])==sum(v['cm'][i][i] for i in range(7))==560
assert sum(x['reject'] for x in v['cases'])==v['rejected']
u=a['usage'];b=s['cost']
assert len(u)==b['requests'] and sum(x.get('http')==429 for x in u)==b['n429']
assert sum(sum(x.get('usage',[])) for x in u)==b['tokens']
assert round(sum(x.get('yuan',0) for x in u),5)==b['estimate']
demo=data('demo')
assert sum(t['tokens'] for e in demo['events'] for t in e.get('traces',[]))==demo['tokens']
print('PASS: 240 orders, 200 report IDs, 5 variants, 634 images, 360 cards,',len(u),'requests')
print('HTTP median seconds',round(median(x['seconds'] for x in a['live']['paced']),2))
