from decimal import Decimal
from quality import check_mm
from batch import inspect_csv
from pathlib import Path
from statistics import median
import json
def mm(v):return f'{v//1000}.{v%1000:03d}'
n=0
for center in [1000,8500,20000,41789,725000]:
    for tol in (1,3,10,30,50,90,100,250,500,750):
        for delta in [-tol-2,-tol-1,-tol,-tol+1,0,tol-1,tol,tol+1,tol+2]:
            x=center+delta
            t=f'孔径 {mm(center)}±{mm(tol)} mm，实测 {mm(x)} mm。'
            m=check_mm(t)
            assert m['out']==(abs(delta)>tol)
            assert ('边界' in m['label'])==(abs(delta)==tol)
            csv=inspect_csv('序号,下限mm,上限mm,实测mm\n'+f'A,{mm(center-tol)},{mm(center+tol)},{mm(x)}')
            assert csv['bad']==m['out'] and csv['edge']==(abs(delta)==tol)
            assert Decimal(csv['points'][0]['delta'])*1000==max(0,abs(delta)-tol)
            n+=1
print('PASS 程序生成的公差边界组合',n,'组，文本与 CSV 均与整数微米参照一致。未调用模型。')
def read(f):return json.loads(Path(f).read_text(encoding='utf8'))
d=read('eval-D-20261220-125653.json')
h=read('eval-H-20261220-125732.json')
p=read('photo-P01.json')
b=read('batch-live.json')
assert len(h)==10 and len(d)==8
for cases in (d,h):
    for x in cases: assert x['mode']=='模型返回' and x['request_id'] and x['total_tokens']==x['prompt_tokens']+x['completion_tokens']
    print(cases[0]['case'][0],'组总数',len(cases),'离线命中',sum(x['offline']==x['expected'] for x in cases),'最终命中',sum(x['final']==x['expected'] for x in cases),'未命中',[x['case'] for x in cases if x['final']!=x['expected']],'中位数ms',median(x['ms'] for x in cases),'总tokens',sum(x['total_tokens'] for x in cases))
assert p['final']==p['expected']=='毛刺' and b['measures']['worst']['id']=='A12'
print('PASS 公开照片与网页批量演示的结果文件核验')

