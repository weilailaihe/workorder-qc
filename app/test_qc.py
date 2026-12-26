from app import app,cv2,np,io,os,datetime
from tempfile import TemporaryDirectory
from unittest.mock import patch
def post(path='/api',**data):
    return c.post(path,data=data,headers={'X-QC':'1'})
def check(desc,v):
    assert v,desc
    print('PASS',desc)
def photo():
    a=np.full((300,400),190,np.uint8)
    a[140:144,60:320]=30
    return io.BytesIO(cv2.imencode('.png',a)[1].tobytes()),'line.png'
with TemporaryDirectory() as tmp:
    print(datetime.now().isoformat(),'本地合成测试，无外部请求')
    app.config.update(TESTING=True,DB=tmp+'/cases.db',SERVER_NAME='127.0.0.1:5189')
    c=app.test_client()
    d=post(note='产品：铝壳 批次：YC-042 工序：转运 不良数：8件 划伤',demo='on').json
    check('批次及数量提取',d['batch']=='YC-042' and d['qty']=='8件')
    check('S01 三项匹配优先于 S05',d['refs'][0][:2]==[3,'S01'] and d['refs'][1][:2]==[1,'S05'])
    check('模拟案例隔离',not post(note='划伤').json['refs'])
    check('文本附件',post(file=(io.BytesIO('支架毛刺'.encode()),'a.txt')).json['kind']=='毛刺')
    check('气孔',post(note='气孔').json['kind']=='气孔')
    check('尺寸偏差',post(note='外径超差').json['kind']=='尺寸偏差')
    check('否定句',post(note='未见划痕').json['kind']=='待复核')
    check('合成暗纹',post(file=photo()).json['kind']=='划伤')
    check('暗纹与毛刺冲突',post(note='毛刺',file=photo()).json['kind']=='待复核')
    check('拒绝空材料',post().status_code==400)
    task=dict(owner='模拟工程师',due='2027-01-05',done='on')
    check('无证据不结案',post('/api/1',**task).status_code==400)
    check('复检记录持久化',post('/api/1',proof='模拟复检20件',**task).json['done'] and c.get('/api').json['items'][-1]['done'])
    with patch.dict(os.environ,OPC_MODEL='mock',OPC_KEY='mock',OPC_URL='https://opencsg.com/aigateway/v1/chat/completions'),patch('app.requests.post') as req:
        req.return_value.status_code=200
        req.return_value.json.return_value={'choices':[{'message':{'content':'{"kind":"毛刺","evidence":"模拟"}'}}]}
        check('模拟模型响应解析',post(note='边缘凸起',online='on').json['kind']=='毛刺')
        req.side_effect=TimeoutError
        check('模拟超时回退',post(note='毛刺',online='on').json['log']['mode'].startswith('调用失败'))

