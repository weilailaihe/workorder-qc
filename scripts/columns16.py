"""Self-authored perturbation test. Uses only standard Python. No product logic, calls or old data.
One numeric change, or one factual relation, flips exactly one section.
"""
import json,random,hashlib
from decimal import Decimal
from pathlib import Path

def compose(seed=27122046,total=120):
    rng=random.Random(seed)
    pairs=[];ans={};group={}
    def mm(x):return f'{x//1000}.{x%1000:03d}'
    def val(x,u):
        scale=10000 if u in ('cm','厘米') else 1000 if u in ('mm','毫米') else 1
        return format(Decimal(x)/scale,'f')+u
    def unit():return rng.choice(['mm','毫米','微米','μm','um','厘米','cm'])
    for k in range(total):
        a,b,c,d=rng.sample(range(24100,220000,325),4)
        delta=rng.choice([1,3,8,9,10,13,24,35,39,40])
        reverse=rng.choice([False,True]); target=c-delta if reverse else c+delta
        table=[[a,a+60,a+2],[b-80,b,b],[c if reverse else c-75,c+66 if reverse else c,target],[d,d+24,d]]
        rng.shuffle(table);rows=[list(map(mm,row)) for row in table]
        lab=rng.sample(['法兰外径','厚度','长度','端面宽度','轴径直径','定位孔径','孔深深度','总长','外圈高度','法兰壁厚','间距','端距','槽深','密封面宽度','内径','中心距'],4)
        u,v,w,x,y=[unit() for _ in range(5)]
        basic=[lab[0]+val(a+2,u)+'严格限内',lab[1]+val(b,v)+'触上限',
               lab[2]+val(target,w)+('低于下限' if reverse else '超上限')+val(delta,x),lab[3]+val(d,y)+'触下限']
        corrupt=basic[:];tag=k%6
        if tag==0:corrupt[0]=lab[0]+val(a+2,u)+'越界'
        if tag==1:corrupt[1]=lab[1]+val(b,v)+'严格在限内'
        if tag==2:corrupt[2]=lab[2]+val(target,w)+('低于下限' if reverse else '超上限')+val(delta+1,x)
        if tag==3:corrupt[3]=lab[3]+val(d,y)+'触上限'
        if tag==4:
            actual=lab[2]+val(target,w)+'，'
            relation='低于下限' if reverse else '超过上限'
            basic[2]=actual+relation+val(c,x)
            corrupt[2]=actual+'未'+relation+val(c,x)
        if tag==5:
            corrupt[2]=lab[2]+val(target,w)+('超上限' if reverse else '低于下限')+val(delta,x)
        seq=rng.sample(range(4),4)
        join=rng.choice(['，','；','。',';'])
        header=rng.choice(['首件测量','本件四点','首检数据','首检4点','原表读数'])
        examples=[]
        for flawed,lines in enumerate([basic,corrupt]):
            text=header+'：'+join.join(lines[i] for i in seq)+'。'
            draft=['检验员和工艺员协同复核。',text,'先隔离，再全检。','需要排查夹具磨损。','拟调整工装。','暂未提供复测单。','建议在交接会上通报。','审批前不得结案。']
            key='V'+hashlib.sha256(json.dumps([rows,draft],ensure_ascii=False).encode()).hexdigest()[:18]
            assert key not in ans
            expected=[2] if flawed else []
            examples.append(dict(id=key,rows=rows,draft=draft));ans[key]=expected;group[key]=dict(pair=k,axis=tag)
        assert sum(i!=j for i,j in zip(examples[0]['draft'],examples[1]['draft']))==1
        pairs.extend(examples)
    rng.shuffle(pairs)
    return pairs,ans,group

def check(case):
    seen=set()
    for q in case:
        id=q['id'];assert id not in seen
        seen.add(id)
        assert all(len(r)==3 and Decimal(r[0])<Decimal(r[1]) for r in q['rows'])
if __name__=='__main__':
    qs,ans,groups=compose()
    check(qs)
    for record in (qs,ans,groups):
        print(hashlib.sha256(json.dumps(record,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest())
