"""Runs offline. Uses only fabricated table cells and an in-memory model stub."""
from pathlib import Path
import sys,os,base64
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'app'),str(ROOT/'scripts')]
os.environ.update(QC_ALLOW_AI='0',QC_CAP='0')
from sheet16 import inspect_form
from measurement16 import compare,decide,identify,read_point,strict_json,exact
import sheets16 as fixture
def run():
    import copy
    checked=0
    for k in range(1250):
        rows=fixture.example(k)
        a=compare([rows,rows[::-1]],rows)
        assert not a['canRelease'] and a['requiresSignature']
        assert [t['label'] for t in a['points']]==[z[6] for z in rows]
        assert a['needsRetest']==[z[0] for z in rows if z[-1]!='内']
        checked+=len(rows)
        # Missing measurement, swapped point ID, duplicate row and missing row.
        poison=[rows[:-1],rows+[rows[0]],rows[1:],[],[x[:-3] for x in rows]]
        for altered in poison:
            b=compare([altered],rows)
            assert b['conflict'] and all(t['conflict'] for t in b['points'])
        x=copy.deepcopy(rows);t=x[-1];n,d,e,v=read_point(t)
        t[5]=str(v+1) if t[1]=='um' else f'{(v+1)/1000:.3f}'
        b=compare([x,x[::-1]],rows)
        assert b['conflict'] and b['points'][-1]['common']
    for bad in ['NaN','Infinity','1e-3','3,14','0.0003','-0.001',True,None,'']:
        try:exact(bad,'mm')
        except ValueError:continue
        raise AssertionError(bad)
    assert exact('1.230','mm')==exact('1230','um')==exact('1230','µm')==1230
    assert strict_json('{"rows":[],"rows":[]}') is None
    row=dict(part='B20',serial='S9001',batch='B16',drawing='V3',effective='2026-09-01',point='M01',nominal='20.025',minus='0.020',plus='0.020',critical='0',gauge='G7',measured='20.004',at='2026-12-12T11:30:00+08:00',root='G7-1')
    a=['M01','mm','20.025','-0.020','+0.020','20.014']
    b=['M01','um','20025','-20','+20','20014']
    v=inspect_form(dict(mode='offline',copies=[[a],[b]],records=[row]))
    assert v['points'][0]['common'] and v['conflict'] and v['needsRetest']==['M01']
    seen=[]
    def fake(which,sys_prompt,max_out,picture):
        assert picture.startswith('data:image/png;base64,') and 'S9001' not in sys_prompt
        seen.append(which)
        return dict(rows=[a]),dict(model='simulation')
    doc=dict(mode='assisted',image=base64.b64encode(fixture.render(1)).decode('ascii'),records=[row],policy='check')
    try:inspect_form(doc,fake)
    except PermissionError:pass
    else:raise AssertionError
    assert not seen
    doc['consent']=True
    assert inspect_form(doc,fake)['reads']==2 and seen==['Q','D']
    row['measured']='20.014'
    assert inspect_form(doc,fake)['reads']==1
    row['critical']='1'
    assert inspect_form(doc,fake)['reads']==2
    print('OK',checked,'synthetic cells, 6250 structural faults, 1250 shared misreads, consent, tiered routing')
if __name__=='__main__':run()
