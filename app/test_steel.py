import io,json
from tempfile import TemporaryDirectory
from app import app
from steel import X,y,root,predict,metrics,build
import numpy as np
with TemporaryDirectory() as td:
    app.config.update(TESTING=True,SERVER_NAME='127.0.0.1:5189',DB=td+'/db')
    c=app.test_client()
    def post(path,**kw):return c.post('/steel/'+path,data=kw,headers={'X-QC':'1'})
    assert c.get('/steel').status_code==200
    raw=(root/'steel-example.csv').read_text(encoding='utf-8-sig')
    r=post('check',file=(io.BytesIO(raw.encode()),'t.csv')).json
    assert len(r)==8 and all(a['source'] and a['score']>=.5 for a in r)
    assert post('check',file=(io.BytesIO(b'a,b'),'t.csv')).status_code==400
    print('PASS 模板与错误表头')
    unseen=raw.splitlines()[0]+'\n'+'42.1,'+raw.splitlines()[1].split(',',1)[1]
    assert predict(unseen)[0]['score'] is None
    print('PASS 未验证数据来源不参与自动排序')
    data=json.loads((root/'steel-results.json').read_text(encoding='utf8'))
    a=np.array(data['rows']);assert np.array_equal(a[:,2],y)
    assert metrics(y,a[:,3])==data['pooled'] and len(a)==1941
    assert int((a[:,3]>=.2).sum())==682 and sum((a[:,3]>=.2)*y)==565
    print('PASS 分流队列与阈值复算')
    d=post('order/1',threshold=50).json
    assert d['kind']=='待复核' and d['demo'] and d['batch']=='UCI-1'
    assert post('order/0',threshold=20).status_code==400 and post('order/1',threshold=101).status_code==400
    print('PASS 复核工单及输入限制')

