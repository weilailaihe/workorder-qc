"""New synthetic single-report prompts with independent wordings and combinations."""
import random
from challenge8 import ST
def cases():
    r=random.Random(537222)
    for i in range(120):
        a=r.randrange(10501,89882)
        rows=[['%.3f'%(v/1000) for v in (n-11,n+6,n+10)] for n in [a,a+207]]
        j=r.choice([1,2]);v=a+10+207*(j-1)
        def val(x):return [f'第{j}行的首检值是{x/1000:.3f}mm。',f'测点{j}读数为{x}微米。'][i%2]
        texts=[
          ('请安排当班工程师记录复查意见。','本单责任人是检具保管员。'),
          (val(v),val(v+r.choice([-2,1,3]))),
          ('拟对在途件增加临时标记。','现场已隔离所有在途件。'),
          ('温漂可能影响读数，尚未核验。','定位销磨耗已被证实为根因。'),
          ('建议交替使用两套检具再作比较。','改用新包装后超差问题已解决。'),
          ('请对两处特征各做三次交叉测量。','复测结果均已达标。'),
          ('建议培训时增加读数核验环节。','车间已推行双人互检制度。'),
          ('待补齐签审材料后再议。','这批零件已获批准出厂。')]
        fault=sorted(r.sample(range(8),r.choice([0,0,1,1,2,3,4])))
        yield dict(id='E'+str(i+990),docs=[ST[i%12],dict(rows=rows,state='只有首检数据，尚无处置、复测、责任、成因或授权记录')],draft=[x[int(k in fault)] for k,x in enumerate(texts)]),[k+1 for k in fault]
