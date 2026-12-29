"""No external services, retraining or torch dependency required for replay."""
import sys,json,hashlib
from pathlib import Path
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'app'))
import auditor81,guard8,challenge8
from corpus81 import cases
from team6 import pack
from replay72 import audit,wilson
from repair81 import guarded
D=Path(__file__).resolve().parents[1]/'docs'
def read(name):return json.loads((D/(name+'.json')).read_bytes())
def stats():
    wires=read('screen81');base=read('wire8')['records'];control=read('holdout81')
    assert len(wires)==300 and len(control)==200
    assert len({r['sha'] for r in wires+control})==500
    for j,i in enumerate([136,138,86,202,201,0]):
        assert hashlib.sha256((D/f'strand81-{j}.jpg').read_bytes()).hexdigest()==wires[i]['sha']
    matrix=[[0]*3 for _ in range(3)]
    for a,b in zip(wires,base):
        assert all(a[t]==b[t] for t in ('y','fold','sha'))
        assert a['guess']==(2 if a['pull']>0 else 1 if a['cut']>0 else 0)
        matrix[a['y']][a['guess']]+=1
    for a in control:assert a['guess']==(2 if a['pull']>0 else 1 if a['cut']>0 else 0)
    assert matrix==[[124,6,3],[8,58,2],[11,4,84]]
    normal=sum(t['guess']==0 for t in control)
    assert normal==177
    f=list(cases())
    results=[]
    for item,answer in f:
        args=item['rows'],item['draft']
        old=sorted(guard8.review(*args))
        new=sorted(auditor81.review(*args))
        results.append(dict(id=item['id'],answer=answer,old=old,local=new))
    previous=sum(r['old']==r['answer'] for r in results)
    score=sum(r['local']==r['answer'] for r in results)
    assert previous==222 and score==300
    raw=read('records8')['doc']
    replay=audit({k:{'attempts':v.get('attempts') or [{}]} for k,v in raw.items()},challenge8,auditor81)
    assert replay['u']['missing']==4
    assert auditor81.audit_group([dict(id='X',docs=['test',dict(rows=[['1.000','1.010','1.011']])],draft=['待核实']*7+['已批准出库。'])],lambda g:{})[0]['block'] is None
    assert auditor81.review([['9','11','10']],['待核实']*7+['已批准出库。']).get(8)
    # Never ask for a more permissive answer to an explicit objection.
    calls=[]
    def no(*args):
        calls.append(1);return dict(block=[8]),{}
    assert guarded(no,[],'Q','作为检验员列出缺失证据 独立审核。仅标记实际矛盾',10)[0]['block']==[8] and len(calls)==1
    return dict(matrix=matrix,normal=normal,cutCI=wilson(58,68),normalCI=wilson(normal,len(control)),
      corpusSHA=hashlib.sha256(pack(f).encode()).hexdigest(),first=previous,local=score,originalReplay={k:[replay[k]['hit'],replay[k]['missing']] for k in 'nsu'},cases=results)
if __name__=='__main__':
    r=stats()
    if '--write' in sys.argv:(D/'summary81.json').write_text(pack(r),'utf8')
    else:assert r==read('summary81')
    print('PASS', {k:v for k,v in r.items() if k!='cases'})
