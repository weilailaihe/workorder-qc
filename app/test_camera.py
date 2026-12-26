"""No outgoing requests and no changes to the user's database."""
from pathlib import Path
from unittest.mock import patch
from collections import Counter
import tempfile,json,io,zipfile
from app import app
from camera import aligned,audit,sample,cv2,np,photos,streak,load
from reference import new_sample,evidence
from control import rawlog
from camera_ui import dataset
from gateways import MAIN
cv2.setNumThreads(1)
meta=load();d=dataset()
assert len(meta)==312 and len({r['stamp'] for r in meta})==312
assert len({k for r in meta for k in r['hash']})==624
assert Counter(r['split'] for r in meta)=={'train':156,'cal':62,'test':94}
assert all(max(r['stamp'] for r in meta if r['split']!='test' and r['y']==y)<min(r['stamp'] for r in meta if r['split']=='test' and r['y']==y) for y in [0,1])
print('PASS 312 same-second pairs, 624 distinct images, chronological within each class')
limit=d['results']['local']['t']
scores=Counter()
with zipfile.ZipFile('pairs.zip') as z:
    for x in d['rows']:
        g=photos(x['id'],z)[1]
        assert aligned(g) and not aligned(cv2.flip(g,1))
        moved=cv2.warpAffine(g,np.float32([[1,0,0],[0,1,30]]),(700,250))
        assert not aligned(moved)
        v,cx,cy=streak(g)
        assert abs(v-x['light'])<.00001 and cx==x['cx'] and cy==x['cy']
        scores[x['y'],int(v>=limit)]+=1
assert scores=={(1,1):61,(0,1):1,(0,0):32}
print('PASS 94 recalculations, 188 misalignments blocked, 1 false positive')
assert not {x['id'] for x in sample()} & {x['id'] for x in new_sample()}
for a,sel in [(audit(),sample()),(evidence(),new_sample()),(rawlog(),new_sample())]:
    assert len(a)==32 and [r['id'] for r in a]==[r['id'] for r in sel]
    assert all(x['y']==y['y'] and x['gateway']==MAIN and x['http']==200 and x['finish']=='stop' and len(x['request_id'])==6 for x,y in zip(a,sel))
    print('PASS',a[0]['case'],sum(x['pred']*x['y'] for x in a),sum(x['pred']*(1-x['y']) for x in a))
with tempfile.TemporaryDirectory() as td,patch('app.requests.post') as call:
    app.config.update(TESTING=True,DB=td+'/qc.db',SERVER_NAME='127.0.0.1:5189')
    c=app.test_client()
    def send(path='/pairs/order',**kw):return c.post(path,data=kw,headers={'X-QC':'1'})
    def post(g,**kw):return send(batch='LOT-01',fixture='on',file=(io.BytesIO(cv2.imencode('.png',g)[1].tobytes()),'photo.png'),**kw)
    assert c.get('/pairs').status_code==200
    assert send(id='P000').status_code==404
    assert send(id='P066',online='on').status_code==400
    assert post(moved,online='on').status_code==422
    assert post(g[:120]).status_code==400
    assert post(g*0).status_code==422 and c.get('/api').json['items']==[]
    assert not post(g).json['demo']
    item=send(id=evidence()[0]['id']).json
    assert item['demo'] and item['kind']=='待复核' and item['evidence'].startswith('历史回放') and 'y' not in item['log']['model_result']
    path='/api/'+str(item['id']);args=dict(owner='A',proof='复核样本演练',done='on',due='2027-01-05')
    assert send(path,**args).status_code==400
    assert send(path+'/review',kind='划伤',who='A',why='不适用于机位').status_code==400
    assert send(path+'/review',kind='未确认裂纹',who='A',why='重新核对原件与机位').json['reviewer']=='A'
    assert send(path,**args).json['done']
    call.assert_not_called()
    print('PASS uploads, no network on misalignment, manual review, close')
    call.side_effect=TimeoutError
    with patch.dict('os.environ',OPC_KEY='demo',OPC_URL=MAIN):
        bad=post(g,online='on').json
        assert bad['kind']=='待复核' and bad['log']['error']=='TimeoutError' and call.call_count==1
    print('PASS API failure remains pending')

