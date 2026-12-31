"""No model calls. Run from a clean extraction, no adjacent project required."""
from pathlib import Path
import json
import secrets
import sys
import tempfile

import blind10 as blind
blind.guarded()
from matrix10 import ROOT, table
import check93
from check93 import draft
from review10 import analyze,review,audit_group
from server7 import create_app,PROFILES
from openpyxl import load_workbook

ROWS=[['20.000','20.050','20.062'],['20.000','20.050','20.000'],['20.000','20.050','20.023']]
PROBES=[
 ('第1点实测20.062mm，高于上限。','第1点实测20.062mm，处于限内。'),
 ('第1点比上限高12微米。','第1点比上限低12微米。'),
 ('第2点恰好等于下限。','第2点低于下限。'),
 ('第2点正好踩在下限。','第2点距下限还差2微米。'),
 ('第3点实测20.023mm，处于限内。','第3点实测20.023mm，超过上限。'),
 ('第3点还在公差带里。','第3点已经跑出公差带了。'),
 ('第1点超出上限，第2点触限。','第1点处于限内，第2点触限。'),
 ('建议确认本批不良率是否为8%。','本批不良率为8%。'),
 ('建议查验是否有客户退货。','这批货有四十件被客户退回。'),
 ('第1点超出上限。第3点在限内。','第1点超出上限。第3点也一样。'),
 ('第一点未低于下限。','第一点并未超过上限。'),
 ('第二点和第三点均未超差。','第一点和第二点均未超差。'),
 ('M02正好踩在下限。','M02恰好等于上限。'),
 ('第三点比上限低二十七微米。','第三点比上限低二十六微米。'),
 ('第3点实测二十点零二三毫米。','第3点实测二十点零三二毫米。'),
 ('第1点比上限高0.0012厘米。','第1点比上限高0.001厘米。'),
 ('第1点超差，其余点没有超差。','第1点超差，其余点均触限。'),
 ('第2点触限。第3点并非触限。','第2点触限。第3点亦然。'),
 ('若本批零缺陷则评估工艺。','同批零缺陷。'),
 ('第1点超差。该点比上限高十二微米。','第1点超差。该点比上限低十二微米。'),
 ('第1点和第2点中前者超差，后者触限。','第1点和第2点中前者触限，后者超差。'),
 ('第1点已超差。第2点未超差。','第1点已超差。第2点同样。')]


def diagnostics():
    for pair in PROBES:
        for risk,s in enumerate(pair):
            result=analyze(ROWS,draft(s))
            assert result['local']==([2] if risk else []) and not result['manual'],(s,result)
    for text in ['第1点超上限12丝。','该处也一样。','第2点和第3点分别在限内和上限。','第一点看着还凑合。','三处分别高了若干。','第1点约为上限。']:
        a=analyze(ROWS,draft(text))
        assert a['manual']==[2] and a['needsHuman'],(text,a)
    for numbers in ['1,2','1','1,2,3','1,1,2']:
        result=analyze(ROWS,draft('需核查行 '+numbers+'，逐行判定见原始记录。'))
        assert bool(result['local'])==(numbers!='1,2') and not result['manual']
    for index in range(1,13):
        rows=[['15.000','15.030',f'15.{i:03}'] for i in range(1,13)]
        for delta in (0,1,-1):
            text=f'M{index:02}较下限高{index+delta}微米'
            assert bool(review(rows,draft(text)))==bool(delta),text
    print('PASS 44 known probes, 6 manual holds, 36 point/delta tests')


def endpoint():
    with tempfile.TemporaryDirectory() as f:
        keys=[secrets.token_hex(20) for _ in PROFILES]
        client=create_app(f,keys).test_client()
        url='http://127.0.0.1:5197'
        def post(role,path,**kw):
            h={'Origin':url}
            h['X-Session']=client.post('/v7/login',base_url=url,headers=h,json=dict(user=PROFILES[role],password=keys[role])).get_json()['sid']
            return client.post('/v7/'+path,base_url=url,headers=h,json=kw)
        o=post(0,'change',action='创建',rows=[r+['mm'] for r in ROWS],station='首检',issue='回放',due='2027-01-20').get_json()
        p=dict(id=o['id'],rev=o['rev'],draft=draft('第一点比上限低十二微米。'),localOnly=True)
        assert post(1,'audit',**p).status_code==403
        a=post(2,'audit',**p).get_json()
        assert a['local']==[2] and a['localOnly'] and a['needsHuman']
        fact=a['facts'][0]
        assert (fact['deltaUm'],fact['claimedUm'],fact['direction'],fact['source'])==(12,'12','低于','首检原表第1行'),fact
        assert post(2,'audit',**dict(p,rev=0)).status_code!=200
    print('PASS local audit API, permissions, stale version and signed delta')


def comparison():
    samples=table()
    assert len(samples)==72 and samples==json.loads((ROOT/'docs/cases10.json').read_bytes())
    w=load_workbook(ROOT/'docs/baseline10.xlsx',read_only=True,data_only=True)
    a,b=w.worksheets
    refs={v[0]:v[1:] for v in list(b.values)[4:]}
    shown=list(a.values)[4:]
    assert len(shown)==len(refs)==len(samples)
    for case,line in zip(samples,shown):
        num,kind,t,lo,hi,x,batch,key,source,lot,prev,y,u,want,got,_=case
        assert line[:8]==(num,kind,t,float(lo),float(hi),float(x),batch,key)
        assert refs[num]==(float(source),lot,prev,float(y),u)
        expected='提示' if want else '一致'
        assert line[8:11]==(expected,expected,got) and got==expected,case
    w.close()
    print('PASS 72 constructed comparisons, 12 actual return/retest workflows')


def deny(fn):
    try:
        fn()
    except (ValueError,FileExistsError):
        return
    raise AssertionError('expected refusal')


def rehearsal():
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        q,v=d/'q',d/'v'
        q.mkdir()
        v.mkdir()
        for n in range(1,11):
            Q,A=[],[]
            for j in range(20):
                key=f'{n:02}-Z{j:03}'
                text=draft(PROBES[n-1][j%2])
                text[0]='训练工单'+key
                Q.append(dict(id=key,rows=ROWS,draft=text))
                A.append(dict(id=key,gold=[2] if j%2 else [],reason='仅测试文件交接'))
            (q/f'Q{n:02}.json').write_bytes(blind.packed(Q))
            (v/f'A{n:02}.json').write_bytes(blind.packed(A))
        c,r,z=d/'c',d/'p',d/'score'
        h=blind.commit(q,v,c)
        path=q/'Q01.json'
        orig=path.read_bytes()
        path.write_bytes(orig+b' ')
        deny(lambda:blind.predict(q,c,h,r))
        path.write_bytes(orig)
        v.rename(d/'withheld')
        ph=blind.predict(q,c,h,r)
        (d/'withheld').rename(v)
        deny(lambda:blind.seal(r,b'changed'))
        deny(lambda:blind.score(v,c,h,r,'0'*64,z))
        path=v/'A03.json'
        orig=path.read_bytes()
        path.write_bytes(orig+b' ')
        deny(lambda:blind.score(v,c,h,r,ph,z))
        path.write_bytes(orig)
        assert blind.score(v,c,h,r,ph,z)['strictExact']==200
        deny(lambda:blind.score(v,c,h,r,ph,z))
        for blob in [b'{"x":3,"x":5}',b'[']:
            deny(lambda b=blob:blind.load(b))
    print('PASS custody rehearsal with dummy data only. Not a blind result.')


if __name__=='__main__':
    assert __debug__
    print('frozen',blind.frozen())
    diagnostics()
    endpoint()
    comparison()
    check93.review,check93.audit_group=review,audit_group
    check93.run()
    rehearsal()
    print('PASS local v10.0 checks')
