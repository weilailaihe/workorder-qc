"""Metamorphic checks for multi-dimensional lists, mixed units and clause integrity."""
import sys,random
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'app'))
import binding16 as b, contest16 as h
from ledger14 import Ledger
from flow5 import Stop
from observed16 import findings
from equations16 import compile_all

def checks():
    rng=random.Random(9608413)
    def render(x,u):
        scale={'mm':1000,'毫米':1000,'cm':10000,'厘米':10000,'微米':1,'um':1,'μm':1}[u]
        places=len(str(scale))-1
        return format(x/scale,f'.{places}f')+u
    def val(x):return render(x,rng.choice(['mm','cm','毫米','厘米','微米','um','μm']))
    def table(q):return Ledger([[f'{x/1000:.3f}' for x in row] for row in q]).points
    count=0
    for i in range(180):
        a,z,k=sorted(rng.sample(range(7000,350000,150),3))
        r=rng.randrange(2,13);u=rng.randrange(11,98)
        rows=[[a,a+30,a],[z,z+7,z+2],[k,k+u,k+u+r]]
        rng.shuffle(rows)
        points=table(rows)
        left=next(p for p in points if p.x==a);top=next(p for p in points if p.low==k)
        for mutation in range(6):
            clauses=['外径'+val(a)+('限内' if mutation==1 else '触下限'),
                     '中心距'+val(z+2)+('越界' if mutation==2 else '限内'),
                     '厚度'+val(k+u+r)+'超上限'+val(r+(mutation==3))]
            if mutation==4:clauses[-1]='厚度'+val(k+u+r)+'，未超过上限'+val(k+u)
            if mutation==5:clauses[1]=top.key+'实测'+val(z+2)
            rng.shuffle(clauses)
            line='测试三点：'+rng.choice(['，','；']).join(clauses)+'。'
            check=b.inspect(points,line)
            assert check and check.ok==(mutation==0),(line,check)
            count+=1
        for bad in ('可能','如果','错误示例','上次复测后','预计','假定','举例'):
            assert not b.inspect(points,bad+line)
            count+=1
        points=table([[a,a+30,a],[a-2,a+13,a]])
        assert b.inspect(points,'长度'+val(a)+'触下限。') is None
        count+=1
    d=['待核']*8
    d[0]='质量已签过到，何时归档？'
    d[4]='不能说工装换好了，请先复核。'
    assert findings(d)[1] and not findings(d)[5]
    assert h.segments('套话“已完成，均合格”不代表事实。请核实？')==['套话“已完成，均合格”不代表事实。','请核实？']
    entries=h.projected(d,{})
    z={k:'P' for k in entries}
    z['D1.1']='R|需签到凭证';z['D1.2']='U|待核对象'
    assert h.decode_claims(z,d,{})[0]['code']=='R'
    for bad in ('R','R|','U','P|a|b','K',1,False,{}):
        try:h.decode_claims(dict(z,**{'D1.1':bad}),d,{})
        except Stop:pass
        else:raise AssertionError(bad)
    print('PASS',count,'numeric and binding tests, plus clause alignment')
if __name__=='__main__':checks()
