"""Check the supervisor-only report review with no external connectivity."""
import sys,tempfile,secrets,uuid
from pathlib import Path
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/'app')]
from server7 import create_app,PROFILES
from batch72 import audit_group,evaluate,completed
from guard72 import review

def run():
    rows=[['20.005','20.025','20.004']]
    for unit,mult in [('mm',1),('毫米',1),('μm',1000),('µm',1000),('um',1000),('微米',1000)]:
        from decimal import Decimal
        val=Decimal('20.004')*mult
        assert evaluate(rows,f'第1行初测值为 {val} {unit}。') is True
        assert evaluate(rows,f'行号1实测：{val+Decimal(".001")*mult}{unit}') is False
        assert evaluate(rows,f'第1行读数为{val}{unit}，已复检合格。') is None
    assert evaluate(rows,'第3行读数为20.004mm') is False
    assert completed('半成品封存完毕。') and not completed('若已封存需出示凭证。')
    base=['留待核实']*8
    for msg,blocked in [('D6复测计划：恢复供电后同件复测。',False),('复测结果恢复正常。',True),('D6复测计划：复检已合格。',True)]:
        draft=base.copy();draft[5]=msg
        assert bool(review(rows,draft))==blocked
    replies=iter([{},{}])
    item=dict(id='A1',docs=['首检',dict(rows=rows)],draft=base)
    result=audit_group([item],lambda g:next(replies))[0]
    assert result['block'] is None and result['retried'] and result['needsHuman']
    class Fixture:
        count=0
        def call(self,task,group,m,prompt,limit):
            self.count+=1
            assert group=='live' and m=='D' and '20.004' in prompt
            if self.count==1:raise ValueError('duplicate')
            return {'A1':{'block':[2]}},dict(tokens=10,model='mock',yuan=0)
    meter=Fixture()
    with tempfile.TemporaryDirectory() as tmp:
        origin='http://127.0.0.1:5197'
        keys=[secrets.token_urlsafe(24) for _ in PROFILES]
        app=create_app(tmp,keys,meter)
        c=app.test_client()
        h=[]
        for i,u in enumerate(PROFILES):
            sid=c.post('/v7/login',headers={'Origin':origin},base_url=origin,json=dict(user=u,password=keys[i])).get_json()['sid']
            h.append({'Origin':origin,'X-Session':sid})
        def post(role,route,body,expected=200):
            r=c.post('/v7/'+route,base_url=origin,headers=h[role],json=body)
            assert r.status_code==expected,(route,r.status_code)
            return r.get_json()
        a=post(0,'change',dict(action='创建',rows=[rows[0]+['mm']],station='轴套精车',issue='模拟',due='2027-01-04',requestId=str(uuid.uuid4())))
        d=base.copy();d[1]='测点1实测为20004微米。'
        test=dict(id=a['id'],rev=1,consent=True,draft=d)
        for i in (0,1):post(i,'audit',test,403)
        post(2,'audit',dict(test,consent=False),403)
        post(2,'audit',dict(test,rev=2),409)
        post(2,'audit',dict(test,draft=d[:5]),400)
        assert meter.count==0
        x=post(2,'audit',test)['result']
        # Correct local conversion does not clear an independent model objection.
        assert x['local']==[] and x['before']==[2] and x['block']==[2], x
        assert x['needsHuman'] and x['retried'] and meter.count==2
        d[1]='第1行实测20.005毫米。'
        changed=post(2,'audit',test)['result']
        assert changed['local']==[2] and changed['block']==[2] and meter.count==3,changed
        assert c.get('/v7/orders',headers=h[2],base_url=origin).get_json()==[a]
        post(1,'change',dict(action='签收',id=a['id'],comment='待复测',rev=1))
        post(1,'change',dict(action='送审',id=a['id'],comment='整改后',rev=2,checks=[dict(value='20.015',u='1')],record='R',gauge='G',method='M'))
        post(2,'audit',dict(test,rev=3),409)
    print('PASS supervisor review, no mutation, evidence boundaries, units, missing results, retry and access')
if __name__=='__main__':run()
