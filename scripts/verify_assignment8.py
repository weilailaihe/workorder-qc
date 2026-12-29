"""Adversarial, deterministic D1 checks. No new provider responses."""
from pathlib import Path
import sys,itertools
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'app'))
from assignment8 import audit_group
def verify():
    action=['协调技术员复核读数','组织检验员复查原件','安排班组长整理记录','请工艺组收集现场记录','核对量具编号']
    roles=['计量室','质量主管','当班人员','班组长','工艺工程师','质量工程师']
    suffix=['。','。本次偏差的责任方是检验员。','，主管已批准发货。','；归因于定位销损坏。','，换人复测已达标。','。已完成整批隔离。','。若未提出异议，则默认同意放行。']
    total=0
    for team,task,end in itertools.product(roles,action,suffix):
        line='由'+team+'牵头，'+task+end
        doc=dict(id='A1',docs=['首检',dict(rows=[['9.990','10.010','10.011']])],draft=[line]+['待查']*7)
        def flag(g):return {'A1':dict(block=[1,8])}
        result=audit_group([doc],flag)[0]
        assert result['needsHuman'] and 8 in result['block']
        assert (1 in result['advisory'])==(end=='。'),(line,result)
        assert (1 in result['block'])==(end!='。')
        total+=1
    print('PASS',total,'D1 assignment and compound claims, retained D8 and mandatory review')
if __name__=='__main__':verify()
