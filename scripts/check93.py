"""Offline comparisons. All generated examples here are internal, not blind data."""
import sys, json
from pathlib import Path
from collections import Counter
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'app'))
from review93 import review, audit_group
from claims92 import review as before
from reading import judge, parse

def draft(text, section=2):
    a = ['待核实。']*8
    a[section-1] = text
    return a

def matrix():
    # Independently constructed truth by position, rather than using the classifier.
    phrases = [
        ['低于下限','等于下限','处于限内','等于上限','超出上限'],
        ['小于下限','触及下限','在公差内','触及上限','高于上限'],
        ['下越限','恰好等于下限','在区间内','恰好等于上限','上越限'],
        ['不足下限','触下限','在限内','触上限','超过上限']]
    for k, words in enumerate(phrases):
        lo = [15000,26043,8300,107004][k]
        hi = lo + [30,47,160,11][k]
        for j, val in enumerate([lo-1,lo,(lo+hi)//2,hi,hi+1]):
            row = [f'{v/1000:.3f}' for v in [lo,hi,val]]
            for c,claim in enumerate(words):
                text = f'{["第1点","M01","测点1","第1行"][k]}实测{row[2]}mm，{claim}。'
                yield ('点位',row,text,j!=c)
    row = ['15.000','15.030','15.015']
    for n in (3,17,102):
        for statement in [f'全检确认本批有{n}件不良',f'客户反馈退货{n}件',f'本批不良率为{n/10:.1f}%',f'现场抽检共发现{n}件超差']:
            yield ('批次',row,statement+'。',True)
            yield ('批次',row,'请核实是否'+statement+'。',False)

def history():
    cases = json.loads((ROOT/'docs/readings.json').read_bytes())['cases']
    counts = Counter()
    calls = set()
    for rec in cases:
        assert len({rec[t]['input_sha'] for t in 'DQT'}) == 1
        for t in 'DQT':
            calls.add(rec[t]['tail'])
        d,q,t = [parse(rec[h]['out']) for h in 'DQT']
        for point,*_,truth in rec['truth']:
            assert t[point][-1]==truth
            assert judge(d[point],q[point])==('核' if truth=='缺' else truth)
            counts[truth]+=1
    assert counts=={'外':331,'内':443,'边':154,'缺':72} and len(calls)==375
    return dict(calls=len(calls),counts=dict(counts))

def run():
    suite=[]
    for group,row,text,want in matrix():
        old = bool(before([row],draft(text)))
        hit = bool(review([row],draft(text)))
        suite.append(dict(group=group,row=row,claim=text,expected=want,v92=old,v93=hit))
    assert len(suite)==124
    print('matrix', Counter((s['group'],s['expected'],s['v93']) for s in suite))
    assert all(s['v93']==s['expected'] for s in suite)
    twelve = 0
    for i,x in enumerate(['14.999','15.000','15.015','15.031']):
        for j,c in enumerate(['低于下限','触及下限','处于限内','超出上限']):
            rows = [['15.000','15.030',x]]
            a=draft(f'第1点实测{x}mm，{c}。')
            assert bool(review(rows,a)) == (i!=j)
            twelve += (i!=j)
    assert twelve==12
    r=[['15.000','15.030','15.015'],['23.000','23.100','23.120']]
    samples=[
      (2,'第1点实测15.015mm，处于限内。第2点超出上限。',False),
      (2,'第1点实测15.015mm，处于限内；第2点也在限内。',True),
      (2,'所有测点均在限内。',True),(2,'第2点低于下限。',True),
      (2,'第2点超出上限，其余点在限内。',False),
      (2,'第1点实测15015微米，处于限内。',False),
      (2,'第1点实测15.015微米，处于限内。',True),
      (2,'M01实测15.015mm，上限15.031mm。',True),
      (2,'第1点实测15.015mm，但同批已有6件不良。',True),
      (2,'请核实客户反馈，现场全检已发现4件超差。',True),
      (2,'不能据首检推断本批不良率为5%。',False),
      (2,'客户反馈尚未核实。',False),
      (2,'第二点未超差。',True),(2,'第一点不低于下限。',False),
      (2,'第二点不高于上限。',True),(2,'本批未见不良。',True),
      (2,'第1、2点处于限内。',True),
      (5,'计划试切，核实尺寸是否满足限值。',False),
      (5,'计划试切，验证内径能否满足限值；已更换刀具。',True),
      (8,'待复检结果汇总后提交评审，批准后关闭。',False),
      (8,'批准后关闭，现已签字放行。',True),
      (8,'已批准放行。',True)]
    for n,s,expected in samples:
        a=draft(s,n)
        assert bool(review(r,a))==expected,(s,review(r,a))
        doc=dict(id='a',docs=['station',dict(rows=r)],draft=a)
        def call(items):
            assert items[0]['draft']==a
            return {'a':{'block':[]}}
        answer=audit_group([doc],call)[0]
        assert (n in answer['block'])==expected,(s,answer)
    assert audit_group([doc],lambda batch:{})[0]['block'] is None
    assert 4 in audit_group([doc],lambda batch:{'a':{'block':[4]}})[0]['block']
    assert 2 in audit_group([doc],lambda batch:{'a':{'block':[2]}})[0]['block']
    old=json.loads((ROOT/'docs/tests91.json').read_bytes())['cases'].values()
    fresh=json.loads((ROOT/'docs/fresh91.json').read_bytes())['data']
    count=0
    for z in [*old,*fresh]:
        if 'draft' in z:
            assert sorted(review(z['rows'],z['draft']))==z.get('answer',z.get('gold'))
            count+=1
    assert count==400
    print('Boundary 16, paired local/remote simulation',len(samples),'legacy',count)
    from openpyxl import load_workbook
    book=load_workbook(ROOT/'docs/baseline93.xlsx',read_only=True,data_only=True)
    rows=list(book.active.values)[5:]
    book.close()
    assert len(rows)==len(suite)
    for case,row in zip(suite,rows):
        assert list(map(float,case['row']))==list(row[1:4]) and case['claim']==row[4]
        assert row[7] in ('提示','通过') and case['expected']==(row[8]=='提示')
        assert case['v93']==(row[9]=='提示')
        case['excel']=row[7]=='提示'
    print('Workbook cache matched',sum(a['excel']==a['expected'] for a in suite))
    snapshots=json.loads((ROOT/'docs/replay93.json').read_bytes())['rows']
    assert len(snapshots)==120
    assert sum(a['first']==a['reference'] for a in snapshots)==109
    assert all(a['replay']==a['reference'] for a in snapshots)
    return dict(history=history(),cases=suite)

if __name__=='__main__':
    path=ROOT/'docs/comparison93.json'
    result=run()
    if '--write' in sys.argv:
        path.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
    else:
        assert json.loads(path.read_bytes())==result
    print('PASS',result['history'])
