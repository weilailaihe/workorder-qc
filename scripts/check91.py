"""Recompute tallies, test file import, denial cases and report controls without network."""
import sys,io,json,hashlib
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'app'))
from proof91 import parse_file,FIELDS,verify
from review91 import review
from flow5 import Stop
from openpyxl import Workbook
from evidence91 import record
def load(file):return json.loads((R/'docs'/file).read_bytes())
def checks():
    sample,doc=record()
    assert parse_file('csv',(R/'docs/gauge91.csv').read_bytes())==doc['records']
    assert parse_file('json',json.dumps(doc['records']).encode())==doc['records']
    w=Workbook();w.active.append(FIELDS);w.active.append(list(doc['records'][0].values()))
    b=io.BytesIO();w.save(b)
    assert parse_file('xlsx',b.getvalue())==doc['records']
    assert verify(sample,doc)['sha256']
    for fault in [dict(root='G7-1'),dict(checked=False),dict(batch='X'),dict(records=[dict(doc['records'][0],effective='2030-01-01')])]:
        try:verify(sample,{**doc,**fault})
        except (Stop,ValueError):pass
        else:raise AssertionError(fault)
    assert not review(sample,['拟调换工装，操作尚未办妥。','未获准转入下道工序。']+['待审。']*6)
    frozen=load('tests91.json')['cases'];again=load('replay91.json')['cases']
    assert frozen.keys()==again.keys() and all(v['sha']==again[k]['sha'] for k,v in frozen.items())
    for j in range(8):
        fp=hashlib.sha256((R/'docs'/f'hold91-{j}.jpg').read_bytes()).hexdigest()
        assert any(v['group']==j and v['sha']==fp for v in frozen.values())
    reports={k:v for k,v in frozen.items() if 'draft' in v}
    assert len(reports)==300 and sum(v['answer']==v['read'] for v in reports.values())==286
    assert all(v['answer']==again[k]['read']==sorted(review(v['rows'],v['draft'])) for k,v in reports.items())
    for source,n in [(frozen,117),(again,149)]:
        pics=[k for k in frozen if k.startswith('photo')]
        assert len(pics)==200 and len([k for k in pics if source[k]['read']])==n
        assert all(source[k]['read'] in (None,frozen[k]['answer']) for k in pics)
    fresh=load('fresh91.json')['data']
    assert len(fresh)==150 and sum('draft' in v and v['result']==v['gold'] for v in fresh)==80
    assert sum(v['kind']=='photo' and bool(v['result']) for v in fresh)==38
    assert all(v['gold']==sorted(review(v['rows'],v['draft'])) if 'draft' in v else v['result'] in (None,v['gold']) for v in fresh)
    print('PASS import CSV, XLSX, JSON, denials, 500 frozen and 150 additional results')
if __name__=='__main__':checks()
