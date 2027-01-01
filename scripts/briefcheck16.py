"""Offline UI contract and three real-receipt fixtures. No remote model is invoked."""
import os,sys,secrets,json,tempfile,statistics,time
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'app'),str(ROOT/'scripts')]
import fast16,contract16,indirect16
from server7 import create_app
from gateways import MAIN

def exercise():
    receipts=[x for x in json.loads((ROOT/'docs/evidence16/workstation.json').read_bytes()) if x['phase']=='f']
    assert len(receipts)==3
    config=dict(OPC_URL=MAIN,OPC_KEY=secrets.token_urlsafe(24),QC_PROFILE='contest',QC_ALLOW_AI='1',QC_CAP='0.1',QC_TRIAL_LOCAL='0')
    with tempfile.TemporaryDirectory() as tmp,patch.dict(os.environ,config),patch('requests.sessions.Session.request',side_effect=AssertionError('network must stay disabled')) as request:
        keys=[secrets.token_urlsafe(24)for _ in range(3)]
        app=create_app(tmp,keys)
        post,p,unchanged=contract16.client(tmp,app,keys)
        body=dict(id=p['id'],rev=p['rev'],localOnly=True,brief16=True,draft=p['draft'])
        times=[]
        for _ in range(10):
            for case in receipts:
                assert case['rows']==contract16.order()[0]
                before=time.monotonic()
                result=post(2,'audit',dict(body,draft=case['draft']))
                times.append(1000*(time.monotonic()-before))
                assert result['fast16'] and result['brief'] and result['localOnly'] and not result['usage']
                assert result['needsHuman'] and not result['release']
                assert set(result['risks'])==set(case['followUp'])
                assert all(i in result['risks']+result['open'] for i in result['unresolved'])
                assert not set(result['risks'])&set(result['open'])
                assert all(x['quote'] in case['draft'][x['section']-1]for x in result['items'])
        assert not request.called and unchanged()
        print('Offline brief review, 30 Flask calls, no approvals or network. Median ms:',round(statistics.median(times),2))
    for person in ('供应商','维修组','操作员','车间','质检部门','质保组'):
        for verb in ('采用','使用','采信','引用','当作','当成','照搬','沿用','认可'):
            for neg in ('未','尚未','没有','暂不','不会','从来没有','不得','不想','没能','并未','未曾','不能','不应当','不再','不打算','不准备','没有人','并未确认','尚不能','不愿意'):
                for noun in ('更换刀具的记录','第三方的报告','前一次的处理结果','外协检验的意见'):
                    text=person+neg+verb+noun+'。'
                    assert not indirect16.find(text,5),text
    print('Checked 4320 negated reliance statements on the auxiliary signal only')
if __name__=='__main__':exercise()
