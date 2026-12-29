"""Disconnect after inspection, check bounded reuse and fresh human sign-off."""
import sys,tempfile,secrets,json,requests
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'app'))
from server7 import create_app,PROFILES
class Fixture:
    inspections=0
    fail=True
    def call(self,job,group,m,prompt,*args):
        if '作为检验员' in prompt:
            self.inspections+=1
            return dict(missing='量具',check='重测',refs=[]),dict(model='fixture')
        if self.fail:raise requests.ReadTimeout()
        if m=='Q':return dict(block=[],reason='待人工核对'),{}
        if '作为工程师' in prompt:return dict(tests=[[1,'量具差','换量具']],common='同件',counter='比对'),{}
        return dict(draft=['原因待核实']*8),{}
def test():
    base='http://127.0.0.1:5197'
    with tempfile.TemporaryDirectory() as tmp:
        meter=Fixture()
        keys=[secrets.token_urlsafe(26) for _ in PROFILES]
        c=create_app(tmp,keys,meter).test_client()
        def login():
            sid=c.post('/v7/login',base_url=base,headers={'Origin':base},json=dict(user=PROFILES[0],password=keys[0])).get_json()['sid']
            return {'Origin':base,'X-Session':sid}
        h=login()
        def run(note='待补证',resume=True):
            data=dict(station='测试',note=note,consent=True,mode='order',rows=[['1.014','1.057','1.058']],resume=resume)
            it=iter(c.post('/v7/live',base_url=base,headers=h,json=data,buffered=False).response)
            assert json.loads(next(it))['step']=='retrieve'
            ticket=json.loads(next(it))['ticket']
            assert c.post('/v7/decision',base_url=base,headers=h,json=dict(ticket=ticket,confirmed=True)).status_code==200
            a=[json.loads(s) for s in it]
            assert a[0]['step']=='confirmed'
            return a
        assert run(resume=False)[-1]['canResume'] and meter.inspections==1
        assert run('换料')[-1]['canResume'] and meter.inspections==2
        a=run()
        assert a[1]['traces'][0]['reused'] and meter.inspections==2
        h=login()
        assert run()[-1]['canResume'] and meter.inspections==3
        meter.fail=False
        assert run()[-1]['step']=='ready' and meter.inspections==3
        assert run()[-1]['step']=='ready' and meter.inspections==4
    print('PASS isolated transient recovery with consent, changed evidence, new login and checkpoint removal')
if __name__=='__main__':test()
