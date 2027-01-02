"""Compare a simple script, a role-aware script and the product on 4 batches of 42 changes.
The role-aware spreadsheet companion is limited to edits with stable identifiers and scope.
"""
from protocol import *
from alternative import key,delta,group
import copy,time
roles=['检验','仓库','工艺','主管']
def role_reset(a,b,prior):
 assert a['alarms']==b['alarms']
 g,h=map(group,[a,b]);assert g.keys()==h.keys()
 changes={}
 for uid,x in g.items():
    y=h[uid]
    if x==y:continue
    affected=set()
    assert len(x)==len(y)
    for (kind,t),(k,u)in zip(x,y):
        assert k==kind
        if t==u:continue
        if k=='sign':affected.add('主管')
        elif k in ('ship','stock','return'):affected.update(('仓库','主管'))
        elif k=='note':affected.update(('工艺','主管'))
        elif k=='reading'and all(t.get(f)==u.get(f)for f in ['station','gauge','source','time']):
            affected.update(('检验','工艺','主管'))
        else:affected.update(roles)
    changes[uid]=affected
 return {(t['id'],t['role']) for t in prior if t['status']=='已补证'and t['role']in changes.get(t['id'],())}
def compare():
 a,prior=[get(H/'private'/n)for n in ['baseline.json','tasks.json']]
 groups=[];answers=[];sets=[];res=[]
 ids=sorted(set(t['id'] for t in prior));assert len(ids)==42
 for code,(name,field,expected) in enumerate([('reading','event',[0,2,3]),('stock','id',[1,3]),('sign','id',[3]),('reading','source',[0,1,2,3])]):
    b=copy.deepcopy(a);rows=b[name]if name!='reading'else b['doc']['rows']
    at={key(r):k for k,r in enumerate(rows)if key(r)in ids}
    edits=[]
    for k in ids:
        j=at[k];r=rows[j];r[field]=20.004 if field=='event'else r[field]+'-REVISED'
        edits.append([name,j,field,r[field]])
    groups.append(edits)
    target={(t['id'],t['role'])for t in prior if t['status']=='已补证' and t['role']in {roles[i]for i in expected}}
    s=time.perf_counter();r=delta(a,prior,b);c={(t['id'],t['role'])for t in r['tasks'] if t['status']=='重开'}
    sec=(time.perf_counter()-s)*1000;s=time.perf_counter();c2=role_reset(a,b,prior);tt=(time.perf_counter()-s)*1000
    answers.append(target);sets.append((c,c2))
    res.append(dict(type=field+':'+name,items=len(edits),expected=len(target),scriptMs=round(sec,2),subsetDiffMs=round(tt,2)))
 out=json.loads(subprocess.check_output(['node',str(H/'delta_profile.cjs')],input=compact(groups).encode()))
 for row,truth,(c,c2),x in zip(res,answers,sets,out):
    d={tuple(t)for t in x['jobs']}
    assert c2==d==truth and truth<=c
    for kind,s in zip(('basic','roleAware','product'),(c,c2,d)):row[kind]=dict(reopened=len(s),extra=len(s-truth),miss=len(truth-s))
    row.update(reviseMs=round(x['ms'],2),restoreBytes=x['bytes'])
 save(H/'private/role_comparison.json',res)
 print([(row['type'],row['expected'],row['basic']['extra'])for row in res])
if __name__=='__main__':compare()
