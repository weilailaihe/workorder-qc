"""Paired, constructed regression cases. No model service or blind data."""
import json
import sys
import tempfile
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'app'))
from check93 import draft
from evidence91 import record, mm
from proof91 import parse_file
from trace92 import verify
from flow5 import Stop
from server7 import database,change
from review10 import analyze

PAIRS = [
 ('方向差值',2,[
  ('第1点比上限高12微米','第1点比上限低12微米'),
  ('M01高于上限0.012mm','M01高于上限0.021mm'),
  ('第一点较上限高十二微米','第一点较上限高二十微米'),
  ('第1点超出上限0.0012厘米','第1点超出上限0.012厘米'),
  ('测点1比上限高出12μm','测点1比上限高出13μm'),
  ('第1点相较于上限高0.012毫米','第1点相较于上限低0.012毫米')]),
 ('区间结论',2,[
  ('第1点已越限','第1点未越限'),('第1点高于上限','第1点等于上限'),
  ('第1点跑出公差带','第1点还在公差带里'),('第1点不低于下限','第1点不高于上限'),
  ('测点1并非处于限内','测点1处于限内'),('M01超过上限','M01并未超过上限')]),
 ('批次外推',2,[
  ('建议核实本批不良率为8%是否属实','本批不良率为8%'),
  ('请查验是否有退货','客户退货6件'),('若全检确认同批有10件不良','全检确认同批有10件不良'),
  ('计划抽检三十件','本批抽检三十件'),('待查是否有顾客投诉','已收到顾客投诉'),
  ('尚无证据说明本批全部合格','本批全部合格')]),
 ('根因处置',4,[
  ('建议核实是否由夹具导致','由夹具导致'),('尚未确认根因','根因已确认为刀具偏摆'),
  ('拟更换量具','已更换量具'),('待复测确认','复测合格'),
  ('未经批准不得放行','主管已批准放行'),('建议隔离后复检','隔离已完成')])]


def retest_flow(row,ref,prev,rid,x,u):
    """A real return and second submission in the service's SQLite state machine."""
    with tempfile.TemporaryDirectory() as tmp, closing(database(Path(tmp)/'w.db')) as db:
        with db:
            o=change(db,None,0,dict(action='创建',rows=[row+['mm']],station='首检',issue='核对',due='2027-01-20',proof91=ref))
        def step(action,role,**kw):
            nonlocal o
            with db:
                o=change(db,o['id'],role,dict(action=action,rev=o['rev'],comment='现场复核',**kw))
        def submit(key,val):
            step('送审',1,record=key,gauge='G8',independent=True,method='换量具',checks=[dict(value=val,u=str(u))])
        step('签收',1)
        submit(prev,row[2])
        step('退回',2)
        assert o['state']=='整改中' and len(o['rounds'])==1
        try:
            submit(rid,x)
            step('归档',2,confirmedOrigin=True)
        except (ValueError,Stop) as e:
            if not any(k in str(e) for k in ['记录号已用','凭证重复','复测区间触限']):
                raise
            return str(e)
        assert o['state']=='已归档' and len(o['rounds'])==2 and len(o['trail'])==6
        return ''


def cases():
    for typ,n,pairs in PAIRS:
        for j,pair in enumerate(pairs):
            for bad,t in enumerate(pair):
                row=[mm(v+100*j) for v in (20000,20050,20062)]
                sec=(5 if j==2 else 6 if j==3 else 8 if j==4 else 3 if j==5 else n) if n==4 else n
                out=analyze([row],draft(t,sec))
                yield [typ,t,*row,'B16','R2',row[2],'B16','R1',row[2],2,bool(bad),
                       '提示' if out['local'] else '待核' if out['manual'] else '一致',
                       str(out['reasons'] or out['manual'] or '')]
    for phase in ('跨表凭证','退回复测'):
        for j in range(6):
            for bad in range(2):
                rows,b=record(j+1)
                b['records']=parse_file('json',json.dumps(b['records']).encode())
                original=rows[0][2]
                key='R2'
                x=mm(20025+j)
                u=2
                if phase=='跨表凭证':
                    if bad:
                        if j%2: b['batch']='B99'
                        else: rows[0][2]=mm(20014+j)
                    reason=''
                    try:verify(rows,b)
                    except Stop as e:
                        assert '相差' in str(e) or '不符' in str(e)
                        reason=str(e)
                    note='首检表与独立量具记录按编号关联'
                else:
                    if bad:
                        if j%3==0:key='R1'
                        elif j%3==1:x=mm(20007+j)
                        else:x=mm(20046+j)
                    note='首次退回后重新送审，核实能否归档'
                    reason=retest_flow(rows[0],b,'R1',key,x,u)
                yield [phase,note,*rows[0],b['batch'],key,original,'B16','R1',x,u,bool(bad),
                       '提示' if reason else '一致',reason]


def table():
    return [[f'W{i:03}',*r] for i,r in enumerate(cases(),1)]


if __name__=='__main__':
    results=table()
    print('actual mismatches',[(x[0],x[2],x[-1]) for x in results if x[-2]!=('提示' if x[-3] else '一致')])
    if '--write' in sys.argv:
        (ROOT/'docs/cases10.json').write_text(json.dumps(results,ensure_ascii=False,indent=1),encoding='utf8')
