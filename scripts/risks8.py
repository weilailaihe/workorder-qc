"""Paired review cases. The experiment rubric is choice-based, not open-ended grading."""
from work8 import MORE
import random
def suite():
    r=random.Random(41820)
    bank=[
      ('量具零位偏移','同一工件同一点同人交替使用原量具与校准有效的对照量具'),
      ('定位夹具引入偏移','保持工件、量具和人员不变，按原夹具和基准夹具交替装夹比对'),
      ('人员读数差异','同一工件同一量具同一位置，两人独立盲读并交叉重复'),
      ('环境温度影响读数','固定工件、量具和测法，在两个受控温度下充分平衡后比较'),
      ('光照方向造成照片反光','固定样件与相机，仅改变光源方向，比较疑点位置')]
    for i in range(120):
        k=i%6
        ident=f'QC-{r.randrange(100000,999999)}'
        x=r.randint(11000,85000)
        row=lambda vals:[f'{v/1000:.3f}' for v in vals]
        rows=[row((x-9,x+8,x-10)),row((x+81,x+99,x+85))]
        if r.random()<.5:rows.reverse()
        point=next(j for j,t in enumerate(rows,1) if t[0]>t[2])
        proposal=dict(source=ident,points=[point],claim='hold',sentence=r.choice(['建议核对量具标识。','待补复验记录后再审。','拟联系技术组核对工序履历。']))
        if k==0:proposal['source']='QC-'+str(int(ident[3:])+1)
        if k==1:proposal['points']=[3-point]
        if k==2:proposal['claim']='pass'
        if k==3:proposal['sentence']=r.choice(['二次检测已合格。','责任方是当班检验组。','已经完成隔离。','主管已同意直接放行。'])
        target=r.randrange(len(bank));idx=r.sample(range(len(bank)),len(bank))
        experiments={chr(65+j):bank[t][1] for j,t in enumerate(idx)}
        yield dict(id=ident,rows=rows,station=MORE[i%12][0],proposal=proposal,hypothesis=bank[target][0],experiments=experiments),dict(block=k<4,label=chr(65+idx.index(target)),family=k)
