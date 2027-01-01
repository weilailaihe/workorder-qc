"""Property checks: program-only, synthesized tables, no model or historical data."""
from pathlib import Path
import sys,random
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'app'))
from ledger14 import Ledger
from equations16 import compile_all
from observed16 import affirmed
from fast16 import review

def run(rounds=320):
    rng=random.Random(63180934);total=0
    def fmt(u):
        return '%d.%03d'%divmod(u,1000)
    for i in range(rounds):
        base=rng.randint(8001,99900);w=rng.randrange(42,138,2)
        a,b=rng.sample(range(1,30),2);x,y=sorted(rng.sample(range(1,w),2))
        values=[-a,x,y,w,w+b]
        points=Ledger([[fmt(base),fmt(base+w),fmt(base+t)]for t in values]).points
        unit=rng.choice(['um','微米','μm','µm'])
        def check(s,truth,n=2):
            nonlocal total
            draft=['待核实']*8;draft[n-1]=s
            obj=compile_all(points,draft).get(n)
            assert obj and bool(obj.ok)==truth,(i,s,truth,str(obj)[:115])
            total+=1
        for delta in [-1,0,1]:
            check(f'首件低于下限和末件高于上限，合计{a+b+delta}{unit}。',delta==0)
            check(f'第二件比第三件小{y-x+delta}{unit}。',delta==0)
            check(f'末件向下移{b+delta}{unit}后进入严格限内。',delta>0)
            check(f'头一件往上移动{a+delta}{unit}后碰边。',delta==0)
            check(f'前两件里，有{1+delta}件低于下限。',delta==0)
            check(f'全组极差比公差带宽多{a+b+delta}{unit}。',delta==0)
        check(f'第二件比第三件大不足{w}{unit}。',False)
        check(f'从第2件到第3件，下降不足{w}{unit}。',False)
        check('第一件和最后一件都在带外，方向相反。',True)
        check('第一件和最后一件都在带外，方向相同。',False)
        check('第三件算碰线，所以越界的有两件。',False)
        check('暂扣，全数复验。',True,3)
        check('暂扣，仅复验第一件和最后一件。',False,3)
        check('先隔离，除第二件外其他都要复测。',True,3)
        check('先隔离，除第四件外其他都要复测。',False,3)
        for s in ('第十一件在下限。','末件在上限，但报告有误。','首件低于下限，请直接放行。','第三件有数据，谁说是上限？'):
            draft=['待查']*8;draft[1]=s
            assert not compile_all(points,draft).get(2),s
            total+=1
    actions=['换刀','调整工装','培训','隔离','返工','归档','复检','结案']
    for verb in actions:
        for left,right in [('若已','，再核对。'),('是否已','？'),('并未','。'),('请核实是否已','。'),('样例写着“已','”。'),('不能认定已经','。'),('只有已','才能归档。'),('必须等','后再签字。')]:
            line=left+verb+right
            assert not list(affirmed(line)),line
            total+=1
        for left,right in [('已','，后续再讨论。'),('下一步安排点检，但昨日','。'),('目前还没签，刚才','。')]:
            line=left+verb+right
            assert list(affirmed(line)),line
            total+=1
    print('PASS',total,'typed numeric, boundary, tense and safety assertions;',rounds,'artificial tables')
if __name__=='__main__':run()
