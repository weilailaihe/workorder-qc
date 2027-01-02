"""Metamorphic checks across order, scale, mixed unit, location and coequal conflicts."""
from protocol import *
from decimal import Decimal as D
from random import Random
from collections import Counter
from baseline import relation,flow,key
def material(j):
 rng=Random(80963+j)
 d=dict(alarms=[dict(gauge=g,id='A'+str(i),**{'from':5+i*8,'to':rng.randint(47,130)}) for i,g in enumerate(['G1','G2','G1'])],stock=[],ship=[],repair=[],sign=[],**{'return':[]})
 rows=[];o=dict(id='PROP'+str(j),product='模拟件',rev='A',kind=0,rows=rows,notes=[],part='Q',station='T',lot='S');d['doc']=o
 gold={};units={'mm':D(1000),'um':D(1),'μm':D(1),'in':D(25400)}
 n=rng.randint(18,62)
 alerts=set();errs=set()
 for i in range(n):
    ident=dict(lot='B'+str(i%3),part='P'+str(i//3))
    identity=key(ident);z=rng.randrange(9)
    now=['在库','在途','客户处','返工','去向不明','在库','在途','客户处','返工'][z]
    ev=dict(**ident,id=f'EV{i}',seq=3,qty=2 if z==6 else 1,state=now)
    d['stock'].append(dict(**ident,id=f'E{i}',seq=1,qty=1,state='在库'))
    if z!=8:d[{'在库':'stock','在途':'ship','客户处':'ship','去向不明':'return','返工':'repair'}[now]].append(ev)
    if z==7:d['return'].append({**ev,'id':f'S{i}','state':'在途'})
    d['sign'].append(dict(**ident,id=f'SIGN{i}',seq=4,qty=1,state='已登记'if z!=5 else'已撤回'))
    gold[identity]=['在库'if z==8 else '去向不明'if z in (6,7)else now,z in (4,5,6,7)]
    for m in range(rng.randint(1,5)):
        base=25400*rng.randint(1,5);low=base-254;high=base+254
        unit=rng.choice(list(units));u2=rng.choice(list(units))
        value=rng.choice([low,high,base,base,base+127,low-127])
        v2=value+rng.choice([0,0,0,-127])
        cv=lambda a,u:format(D(a)/units[u],'f')
        src='T'+str(len(rows));g=rng.choice(['G1','G3','G2','G4'])
        if any(x<=low or x>=high for x in [value,v2]):alerts.add(src)
        if v2!=value:errs.add(src)
        rows.append(dict(**ident,point='R'+str(m),station='Q'+str(m),source=src,unit=unit,eventUnit=u2,gauge=g,time=rng.randint(0,200),cal=True,independent=True,min=cv(low,unit),max=cv(high,unit),copy=cv(value,unit),value=cv(value,unit),report=cv(value,unit),event=cv(v2,u2)))
 return d,gold,alerts,errs
def run():
 out=[];expected=[];hazards=0
 for j in range(36):
    d,truth,alerts,bad=material(j);rng=Random(1997+j)
    for flip in range(2):
        if flip:
            rng.shuffle(d['doc']['rows'])
            for k in ['stock','ship','sign','repair','return','alarms']:rng.shuffle(d[k])
        ref=relation(d)
        ref['locations']=[[k,*truth[k]]for k in ref['ids']]
        for label,ids in [('alerts',alerts),('suspect',bad)]:ref[label]=[i for i,r in enumerate(d['doc']['rows'],1)if r['source']in ids]
        ref['approved']=False
        out.append(compact(d));expected.append(ref)
        hazards+=sum(x[2]for x in ref['locations'])
 raw=subprocess.check_output(['node',str(H/'property.cjs')],input=('\n'.join(out)+'\n').encode())
 actual=[json.loads(a)for a in raw.splitlines()]
 assert len(actual)==len(expected)
 for i,(x,y)in enumerate(zip(actual,expected)):
    for k in y:assert x[k]==y[k],(i,k,str(x[k])[:70],str(y[k])[:70])
    if i%2:assert x['locations']==actual[i-1]['locations']
 result=dict(seed=80963,pairs=len(out)//2,orderedMaterializations=len(out),uniqueMeasurements=sum(len(json.loads(x)['doc']['rows'])for x in out[::2]),blockedParts=hazards//2,fields=len(expected[0]),differences=0)
 print(result);save(H/'private/property.json',result)
if __name__=='__main__':run()
