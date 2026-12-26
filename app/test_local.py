import os,sys
from unittest.mock import patch
from tempfile import TemporaryDirectory
from pathlib import Path
os.environ.update(OPC_KEY='test-only',YANCHENG_API_KEY='test-only')
from local_trial import app
from gateways import access
with TemporaryDirectory() as td:
    app.config.update(DB=str(Path(td,'test.db')),TESTING=True,SERVER_NAME='127.0.0.1:5189')
    c=app.test_client()
    assert c.get('/visit.html').status_code==200 and b'visit.html' in c.get('/trial').data
    assert not access() and not c.get('/api').json['ready']
    assert c.get('/trial').status_code==200 and c.get('/pairs').status_code==200
    assert c.post('/api',data={'note':'测试','online':'on'},headers={'X-QC':'1'}).status_code==400
    assert c.post('/pairs/order',data={'id':'P269'},headers={'X-QC':'1'}).status_code==200
    print('PASS offline trial loads no credentials, real requests disabled, local evidence available')

