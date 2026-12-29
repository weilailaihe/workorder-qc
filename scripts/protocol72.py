"""Paired synthetic orders and an HTTP client. No credentials, no network at import."""
from hold7 import orders,grade
from work7 import stations,pipeline
from team6 import direct,inspect_rows,pack
import uuid,requests,time,json
from decimal import Decimal

def cases():
    for i,(case,gold) in enumerate(orders(61,7293129)):
        station,items,*_=stations[i%len(stations)]
        yield dict(case,station=station,note=items.split()[i//len(stations)%5]+'首检。'+case['note']),gold

def score(events,gold,stage):
    ev={e.get('step'):e for e in events}
    if stage=='one':return grade(events[0].get('result',{}),gold)
    if stage=='final':return grade(ev.get('ready',{}).get('result',{}),gold)
    if 'writer' not in ev:return [False]*4
    rows=ev['compute']['decision']
    return grade(dict(codes=[r['code'] for r in rows],delta=[r['delta'] for r in rows],
            tests=ev['engineer']['tests'],draft=next(e['draft'] for e in events if e.get('step')=='writer')),gold)

def compare(case,mode,call):
    if mode=='duo':
        for e in pipeline(case,call,False):
            yield e
            if e['step']=='writer':break
    else:
        prompt=direct(case)
        if mode=='calc':prompt+='；按以下程序复算结果核对各行，勿补写正常行：'+pack(inspect_rows(case['rows']))
        data,t=call('Q',prompt,1450)
        yield dict(result=data,traces=[t])

def live(host,headers,item,gold,stop=False,reaudit=False):
    start=time.monotonic()
    s=requests.Session();s.trust_env=False
    def post(role,route,p,code=200):
        res=s.post(host+'/v7/'+route,headers=headers[role],json=p,timeout=240 if route=='audit' else 12)
        if res.status_code!=code:
            raise RuntimeError(f'操作 {route} HTTP {res.status_code}，预期 {code}；先核对保存版本')
        return res.json()
    draft=None
    with s.post(host+'/v7/live',headers=headers[0],json=dict(item,consent=True),stream=True,timeout=240) as r:
        r.raise_for_status()
        for line in r.iter_lines(chunk_size=1):
            e=json.loads(line)
            ticket=e.pop('ticket',None)
            if ticket:
                ok=all([v[k] for v in e['decision']]==gold[k2] for k,k2 in [('code','codes'),('delta','delta')])
                if 'rows' in gold:ok=ok and e['rows']==gold['rows'] and not gold.get('conflict')
                post(0,'decision',dict(ticket=ticket,confirmed=ok and not stop))
                assert ok
            if 'draftId' in e:draft=e.pop('draftId')
            yield dict(e,elapsed=round(time.monotonic()-start,2))
    if not draft:return
    assert not stop
    def change(role,action,code=200,**extra):
        return post(role,'change',dict(action=action,requestId=str(uuid.uuid4()),**extra),code)
    a=change(0,'创建',rows=[r+['mm'] for r in (gold['rows'] if 'rows' in gold else item['rows'])],station=item['station'],issue=item['note'],due='2027-01-07',draftId=draft)
    if a['ai']['rows']!=a['rows']:raise ValueError('首检建单后读数不一致')
    yield from complete(a,post,start,reaudit)

def complete(a,post,start,reaudit=True):
    """Continue a saved order at revision 1, without duplicating creation or the original draft."""
    if a['rev']!=1 or a['state']!='待签收':raise ValueError('需要未签收的首检工单')
    def change(role,action,code=200,**extra):
        return post(role,'change',dict(action=action,requestId=str(uuid.uuid4()),**extra),code)
    idx=a['id']
    if reaudit:
        original=a['ai']['events'][-1]['result']['draft']
        reply=post(2,'audit',dict(id=idx,rev=1,consent=True,draft=original))
        if reply.get('pending') or reply['result'].get('block') is None:
            yield dict(step='audit_pending',rev=1,faults=reply.get('faults',[]),elapsed=round(time.monotonic()-start,2))
            return
        yield dict(step='second',**reply,elapsed=round(time.monotonic()-start,2))
    def step(i,act,rev,code=200,**extra):
        return change(i,act,code,id=idx,rev=rev,comment='模拟复核 '+act,**extra)
    step(1,'签收',1)
    for turn in range(2):
        checks=[dict(value=format((Decimal(l)+Decimal(h))/2,'.3f') if turn else l,u='1') for l,h,x in a['rows']]
        step(1,'送审',2+2*turn,checks=checks,method='逐点重测',gauge='模拟千分尺',record='SIM-'+str(turn))
        if not turn:
            reason=step(2,'归档',3,409)['error']
            step(2,'退回',3)
    z=step(2,'归档',5)
    assert z['state']=='已归档' and len(z['rounds'])==2 and z['rev']==6
    yield dict(step='closed',rejection=reason,actions=[[v['actor'],v['action']] for v in z['trail']],elapsed=round(time.monotonic()-start,2))

def regression():
    for i,(case,gold) in enumerate(orders(30,913701)):
        station,items,*_=stations[i%len(stations)]
        yield dict(case,station=station,note=items.split()[(i+2)%5]+'换线复查。'+case['note']),gold
