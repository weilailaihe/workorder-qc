"""Offline verification for the new workbench. Does not send requests or read user data."""
import sys,json,tempfile,os,subprocess,zipfile,io,xml.etree.ElementTree as ET
from pathlib import Path
from unittest.mock import patch
from concurrent.futures import ThreadPoolExecutor
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'app'))
os.environ['QC_ALLOW_AI']='0'
import studio as s
from recheck100 import tasks
from quality import check_mm
from check_binding import check
def ok(flag,what):
    if not flag:raise RuntimeError(what)
    print('PASS',what)
def read(name):return json.loads((root/name).read_text(encoding='utf-8-sig'))
log=[json.loads(l) for l in (root/'app'/'qc100-live.jsonl').read_text(encoding='utf8').splitlines()]
study=read('docs/study.json');smoke=read('docs/checks.json')
allcalls=log+smoke['records']+[smoke['report']['trace']]
ok(len({v['request_id'] for v in allcalls})==103 and all(len(x['request_id'])==6 and x['http']==200 and (x is allcalls[-1] or x['finish']=='stop') for x in allcalls),'103 distinct abbreviated successful traces')
ok([sum(x['usage'][k] for x in allcalls) for k in ['prompt_tokens','completion_tokens','total_tokens']]==[13983,3074,17057],'daily usage reconciled without inferring recognition')
ok(check(smoke)['technical']=='2/2' and all(smoke['report']['data']['D'+str(i)] for i in range(1,9)),'two classifications and eight report sections')
truth={x['case']:x for x in tasks()}
ok(len(log)==len(study)==100 and set(truth)=={x['case'] for x in log},'all 100 planned orders present')
ok(all(all(x[k]==z[k] for k in ('case','evidence','kind')) and truth[x['case']]['truth']==z['truth'] and truth[x['case']]['note']==z['note'] and check_mm(z['note'])['label']==z['calc'] for x,z in zip(log,study)),'web playback matches receipts and independent calculations')
ok([sum((x['truth']=='超差')==a and x['kind']=='尺寸偏差' for x in study) for a in [True,False]]==[17,4],'17 model positives and 4 false positives')
v=read('app/shift-results.json')
ok(v['prior']['NEU']['before']['fn']==180 and v['magnetic']['calibrated']['fp']==60,'cross-source failures retained')
for f in ['qc','desk','edge','files']:subprocess.run(['node','--check',str(root/'docs'/(f+'.js'))],check=True)
ok(True,'four browser scripts parsed')
node=r"""
const fs=require('fs'),assert=require('node:assert/strict'),vm=require('node:vm');
for(let name of ['qc','edge','files'])vm.runInThisContext(fs.readFileSync(name+'.js','utf8'));
for(let x of JSON.parse(fs.readFileSync('study.json','utf8'))){
 const r=QC.check(...x.note.match(/[\d.]+/g));
 assert.equal(r.out,x.truth==='超差');assert.equal(r.border,x.truth==='边界');
}
assert.equal(QC.check(20,'.05'.padStart(4,'0'),'19.949999').delta,'0.000001');
for(let x of ['','NaN','19.1234567','1e8','-1','Infinity'])assert.throws(()=>QC.check(20,'0.05',x));
let csv=fs.readFileSync('measure.csv','utf8').trim().split(/\r?\n/).map(l=>l.split(','));
assert.equal(QC.batch(csv).filter(v=>v.out).length,2);
assert.throws(()=>QC.batch([...csv,csv[1]]));
assert.equal(QC.roi(300,4,60,70,300,3000).net,540);
assert.equal(QC.roi(0,4,60,70,300,3000).months,null);
assert(QC.reference('工件温升',['档案','工件温升复测'])[0][0]===1);
const raw=fs.readFileSync(0);
for(let i=0;i<3;i++){
 let x=QC.scan(raw.subarray(i*275000,(i+1)*275000),edge),e=Object.values(edge.examples)[i];
 assert(Math.abs(x.score-e.score)<.00001);assert(Math.abs(x.drift-e.drift)<.00001);
 assert.equal(x.signal,[true,false,true][i]);
}
download=(b)=>process.stdout.write(b);word(['8D 核对','单位 mm','记录 <A&B>']);
"""
import numpy as np,cv2,base64
edge=json.loads((root/'docs/edge.js').read_text(encoding='utf8').strip().split('=',1)[1].rstrip(';'))
imgs=b''.join(cv2.imdecode(np.frombuffer(base64.b64decode(r['data']),np.uint8),0).tobytes() for r in edge['examples'].values())
doc=subprocess.check_output(['node','-e',node],cwd=root/'docs',input=imgs)
ok(True,'browser parity on 100 orders, invalid input, batch, cost, retrieval, three image scores')
with zipfile.ZipFile(io.BytesIO(doc)) as z:
    ok(z.testzip() is None and '记录 <A&B>' in ''.join(ET.fromstring(z.read('word/document.xml')).itertext()),'Word package checksum, XML and escaping')
with tempfile.TemporaryDirectory() as td:
 s.app.config.update(DB=td+'/temp.db',TESTING=True)
 row=dict(name='测点',lo='19.95',hi='20.05',value='20.08',out=True,border=False,delta='0.03',kind='超上限')
 d=dict(owner='test',rows=[row],focus=row,photo=None,kb=[],sample=True,proof='')
 url='http://127.0.0.1:5191'
 def run(v,i,op='step',doc=d,origin=url,key=None,measure=None):
    with s.app.test_client() as c:
        return c.post('/studio-api/'+op,base_url=url,json=dict(ticket='TEST',version=v,data=doc,measure=measure,gauge=dict(type="测长仪",res="1",u="2",cal="有效")),headers={'Origin':origin,'X-Role-Key':key or s.keys[i]})
 ok(run(0,0,key='bad').status_code==403 and run(0,0,origin='https://example.com').status_code==403,'anonymous and cross-site updates rejected')
 ok(run(0,1).status_code==403,'wrong role rejected')
 ok(run(0,0,doc={**d,'rows':[dict(row,delta='0.00')]}).status_code==400,'changed measurements rejected')
 with ThreadPoolExecutor(5) as pool:codes=list(pool.map(lambda _:run(0,0).status_code,range(5)))
 ok(sorted(codes)==[200,409,409,409,409],'concurrent writes result in one owner of the version')
 ok(run(1,1).status_code==400,'missing evidence rejected')
 d['proof']='量具 C-01 / 复测 20.000 mm，复测在区间内，待主管确认。模拟第三方复检单 008'
 ok(run(1,1).status_code==200 and run(2,2,doc={**d,'owner':'unauthorized'}).status_code==409,'reviewer cannot rewrite the record')
 ok(run(2,2).status_code==200 and run(3,2).status_code==409 and len(run(3,0,'read').json['trail'])==3,'immutable final state and audit trail')
 m=['19.95','20.05','20.08']
 ok(run(3,1,'assist',measure=m).status_code==503,'cloud opt-in disabled by default')
 with patch.dict(os.environ,QC_ALLOW_AI='1',OPC_KEY='dummy',OPC_URL=s.MAIN),patch.object(s,'call',return_value=({'test1':'核查模拟量具','test2':'复测模拟工件'},{'request_id':'demo01'})):
    ok([run(3,0,'assist',measure=m).status_code for _ in range(4)]==[200,200,200,429],'three requests per minute with mock model')

if __name__=='__main__':
    subprocess.run([sys.executable,'-B','-X','utf8',str(root/'scripts/check_readings.py')],check=True)
    subprocess.run([sys.executable,'-B','-X','utf8',str(root/'scripts/check_v3.py')],check=True)
    subprocess.run([sys.executable,'-B','-X','utf8',str(root/'scripts/test_audit.py')],check=True)
    for check in ('test_flow5.py','test6.py'):
        subprocess.run([sys.executable,'-B','-X','utf8',str(root/'scripts'/check)],check=True)


