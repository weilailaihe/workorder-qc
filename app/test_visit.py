import copy,json,subprocess
from verify_visit import verify
from pathlib import Path

def make(n):
    rows=['单号,序号,下限mm,上限mm,实测mm']
    for i in range(1,n+1):
        x=['20.05','19.94','20.050001','20.000000','19.95','20.15'][i%6]
        rows.extend([f'P{i:02},A01,19.95,20.05,{x}',f'P{i:02},A02,19.95,20.05,{x}',f'P{i:02},A03,19.95,20.05,20.{i:03}'])
    return '\r\n'.join(rows).replace(',','\t' if n==6 else ',')
raws={n:make(n) for n in [6,30]}
logs=json.loads(subprocess.check_output(['node','visit_replay.js'],input=json.dumps(list(raws.values())).encode(),timeout=20))
assert len(logs)==8
for j,test in enumerate(logs):
    n=test['n'];s=test['state'];result=verify(raws[n],s)
    assert result==test['brief']
    assert ('信号' in result['verdict'])==(j==4)
    assert all(k not in json.dumps(result) for k in ['A01','P01','wall','sources','logs','ans','sha256'])
    if j%4==1:assert result['netMs']<0
    if j%4==2:assert result['after']['risk']==1 and result['newWrong']==1
    if j%4==3:assert result['restores']==1
print('PASS visit page simulation, 6/30 pairs, CSV and TSV, authorization and practice isolation')
print('PASS all eight reports independently recomputed using Python Decimal')
print('PASS no benefit for exploratory, time loss, quality risk or interruption')
print('PASS anonymous reports exclude raw measurements, timestamps and answers')
for change in ['role','time','sample','missing','review','source']:
    bad=copy.deepcopy(s);raw=raws[n]
    if change=='role':bad['logs'][0]['who']='B'
    if change=='time':bad['logs'][0]['ms']+=501
    if change=='sample':bad['logs'][1]['id']='P01'
    if change=='missing':bad['logs'].pop()
    if change=='review':bad['review']['witness']=False
    if change=='source':raw=raw.replace('19.94','19.99')
    try:verify(raw,bad)
    except ValueError:continue
    raise AssertionError(change)
assert 'connect-src' not in Path('visit.html').read_text(encoding='utf-8-sig') and "default-src 'none'" in Path('visit.html').read_text(encoding='utf-8-sig')
print('PASS invalid roles, timing, missing data, edited source, and missing witness rejected')

