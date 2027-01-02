"""Independent simulated inspection logs. No training documents and no external data."""
from pathlib import Path
import json,random,collections,sys
from decimal import Decimal
from protocol import compact
from baseline import relation
def generate(j,n,arm):
    assert 0<=j<2000 and arm in ['aslogged','bytool','narrow','thinking']
    rng=random.Random(82720+j*913)
    start=10000+7*j;lot_base=20000+j*7;serial=5000+rng.randint(10,220)
    readings=[];oracle=set();idx=list(range(n));rng.shuffle(idx)
    # A workpiece is measured between one and three times across eight gauges.
    source_ids=rng.sample(range(110000,950000),n)
    for i in range(n):
        p=i//3;g=(p*11+p//9+j)%8+1
        when=start+i;lot='L'+str(lot_base+p//160);part='P'+str(serial+p%160)
        x=rng.randrange(20006,20025)
        readings.append([lot,part,'G'+str(g),when,'M'+str(source_ids[i]),'S'+str((p+i)%5+1),str(Decimal(x)/1000),'mm'])
    alerts=[]
    a,b=sorted(rng.sample(range(100,n-255),2))
    b=min(n-165,max(b,a+134))
    for z,position in enumerate([a,b][:1+j%2]):
        # Force both endpoints to occur on the target gauge.
        gauge=readings[position][2]
        hits=[k for k in range(position+34,position+124) if readings[k][2]==gauge]
        end=hits[rng.randrange(len(hits))]
        alerts.append(dict(gauge=gauge,id='W'+str(z+1),**{'from':start+position,'to':start+end}))
        for k in range(position,end+1):
            if readings[k][2]==gauge:oracle.add(tuple(readings[k][:2]))
    # Different problems: boundary, below limit, and missing unit; include equivalent conversions elsewhere.
    z=j%4
    tweaks=rng.sample([i for i,r in enumerate(readings) if tuple(r[:2])not in oracle],3)
    for t,i in enumerate(tweaks[:z]):
        if t==0:readings[i][-2:] = ['20.005','mm']
        if t==1:readings[i][-2:] = ['20004','um']
        if t==2:readings[i][-1]=''
        oracle.add(tuple(readings[i][:2]))
    for i in idx[:n//27]:
        if i not in tweaks:
            readings[i][-2:]=[str(int(Decimal(readings[i][-2])*1000)),'um']
    rows=[readings[i] for i in idx]
    if arm=='bytool':rows.sort(key=lambda r:(r[2],r[3]))
    title='某厂轴套批次质量复核。只能查表，不能放行。请列出需要追查的全部工件，每件以批次和件号共同去重。满足任一条件即可纳入。①量具编号与异常时窗匹配，且采集时序在起止之间，含两端。②任一读数小于等于20.005毫米或大于等于20.025毫米。③单位缺失。mm为毫米，um为微米，1毫米=1000微米。各次测量独立，不能以合格复测覆盖原异常。只输出JSON二维数组，每项形如["L12345","P1234"]，不要其他文字。'
    if arm=='bytool':title+='所有原始记录已按量具、采集时序升序排列。分别检查时窗，再检查全表上下限和单位。'
    keys=['批次','件号','量具','采集时序','采集编号','工位','读数','单位']
    if arm=='narrow':
        rows=[r for r in rows if (not r[-1] or (Decimal(r[-2])*(1000 if r[-1]=='mm' else 1)) not in range(20006,20025)) or any(w['gauge']==r[2]and w['from']<=r[3]<=w['to']for w in alerts)]
    prompt=title+compact([alerts,keys,rows])+'请给出全部待追查批件对，命中任一条件即可。异常时窗'+compact(alerts)
    return prompt,alerts,rows,sorted([list(x)for x in oracle])
def build(j,alerts,rows):
    out=dict(doc=dict(id='QC-'+str(j),product='轴套',lot='多批',part='多件',station='多工位',rev='V1',kind=2,notes=[],rows=[]),alarms=alerts,ship=[],stock=[],sign=[],repair=[])
    out['return']=[]
    for lot,p,g,t,src,site,v,u in rows:
        lo,hi=('20005','20025') if u=='um'else('20.005','20.025')
        out['doc']['rows'].append(dict(lot=lot,part=p,gauge=g,time=t,source=src,station=site,value=v,event=v,copy=v,report=v,unit=u,min=lo,max=hi,point='外径',independent=True,cal=True))
    return out
def result(raw):
    try:
        x=json.loads(raw.strip().strip(chr(96)).removeprefix('json').strip())
        if type(x)!=list or not all(type(row)==list and len(row)==2 and all(type(v)==str and v for v in row)for row in x):return None
        return sorted(x)
    except (AttributeError,ValueError):return None
if __name__=='__main__':
 for i in range(4):
    prompt,alerts,rows,oracle=generate(i,3400,'aslogged');p=build(i,alerts,rows)
    print(i,len(prompt.encode()),len(oracle),len(alerts))
    assert sorted([json.loads(x)for x in relation(p)['ids']])==oracle
# Fixed-target recheck. The full-list pilot is scored separately and cannot enter here.
def audit(j,n,arm):
    assert arm in ('log8','sort8','rows8')
    old,windows,rows,truth=generate(j,n,'aslogged')
    rng=random.Random(702921+j)
    risk=set(map(tuple,truth))
    universe={tuple(r[:2])for r in rows}
    safe=universe-risk
    def limited(r):return not r[-1] or (int(Decimal(r[-2])*(1000 if r[-1]=='mm'else 1))not in range(20006,20025))
    def edge(r):return any(r[2]==a['gauge'] and r[3] in (a['from'],a['to']) for a in windows)
    endpoints=sorted({tuple(r[:2])for r in rows if edge(r)})
    abnormal=sorted({tuple(r[:2])for r in rows if limited(r)})
    priority=set(abnormal)
    priority.add(endpoints[rng.randrange(len(endpoints))])
    pos=min(len(risk),max(len(priority),rng.randint(2,5)))
    priority.update(rng.sample(sorted(risk-priority),pos-len(priority)))
    # One decoy of the same serial in a different batch. The others are from a similar time or random.
    same=sorted(s for s in safe if s[1] in {p[1] for p in priority})
    near=sorted({tuple(r[:2]) for r in rows if any(a['from']<=r[3]<=a['to'] for a in windows)} & safe)
    # Short tables may not have a same-part decoy for this positive selection.
    # Sample from other known-safe parts instead of inventing or dropping a row.
    others={rng.choice(same or sorted(safe)),rng.choice(near)}
    others.update(rng.sample(sorted(safe-others),8-pos-len(others)))
    asks=sorted(priority|others);rng.shuffle(asks)
    assert len(asks)==8 and set(asks)<=universe
    y=['1'if k in risk else '0'for k in asks]
    query=[list(k)for k in asks]
    focus=sorted([r for r in rows if tuple(r[:2])in asks],key=lambda r:r[3])
    tags=[]
    for k in asks:
        group=[r for r in focus if tuple(r[:2])==k]
        tags.append('缺单位'if any(not r[-1]for r in group)else '触限或越限'if any(limited(r)for r in group)else '时窗端点'if any(edge(r)for r in group)else '时窗内'if k in risk else '跨批重号'if k in same else '未命中')
    if arm=='sort8':rows.sort(key=lambda r:(r[2],r[3]))
    if arm=='rows8':rows=focus
    title='抽查指定的八个轴套，判断是否需要追查。批号和件号必须一起匹配，件号会在不同批次复用。任意一次测量满足下面任一项即需追查。①该行量具命中对应异常时窗，采集时序起止均包含。②读数小于等于20.005毫米或大于等于20.025毫米。③单位空白。mm表示毫米，um表示微米，1毫米=1000微米。不可用其他测点抵消异常。只输出8个连续数字，按提问顺序，需追查为1，不需为0，不加标点或解释。'
    if arm=='sort8':title+='测量表已按量具和采集时序升序排列。'
    if arm=='rows8':title+='本表已完整取出指定批件的所有测点。'
    keys=['批号','件号','量具','采集时序','采集编号','工位','读数','单位']
    prompt=title+compact([query,windows,keys,rows])+'只返回8个连续的0或1。量具异常时窗与抽查的批号件号如下。'+compact([windows,query])
    return prompt,windows,rows,y,query,tags,focus
