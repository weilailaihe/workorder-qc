"""Paired offline benchmark of two local Flask endpoints with equal input and output."""
from pathlib import Path
from tempfile import TemporaryDirectory
import io,time,statistics as st,json,zipfile,random,sys,hashlib
from unittest.mock import patch
from app import app
from camera_ui import dataset
root=Path(__file__).parent
def run():
    ids=[r['id'] for r in random.Random(202701).sample(dataset()['rows'],30)]
    with zipfile.ZipFile(root/'pairs.zip') as z:pics=[z.read(k+'1.png') for k in ids]
    c=app.test_client()
    def post(path,**kw):
        r=c.post('http://127.0.0.1:5189/pairs/'+path,data=kw,headers={'X-QC':'1'})
        if not r.is_json or r.status_code!=200:raise ValueError((r.status_code,r.get_data()[:100]))
        return r.json
    def job(method,k,td):
        app.config['DB']=str(Path(td,f'{method}-{k}.db'))
        def file(i):return (io.BytesIO(pics[i]),ids[i]+'.png')
        start=time.perf_counter_ns()
        if method=='single':
            data=[post('order',file=file(i),fixture='on',batch='LOT-'+str(i+1).zfill(2)) for i in range(30)]
        else:data=post('batch',file=[file(i) for i in range(30)],batch='LOT',fixture='on')
        t=round((time.perf_counter_ns()-start)/1e6,3)
        for r in data:
            r['log'].pop('time')
            assert r['kind']=='待复核' and not r['done'] and not r['demo'] and not r['evidence']
        assert len(data)==30
        return t,hashlib.sha256(json.dumps(data,sort_keys=True).encode()).hexdigest()
    rows=[]
    with TemporaryDirectory() as td,patch('app.requests.post') as network,patch.dict(app.config,TESTING=True):
        for k in range(21):
            seq=['single','batch'] if k%2 else ['batch','single']
            out={method:job(method,k,td) for method in seq}
            assert out['single'][1]==out['batch'][1]
            if k:rows.append(dict(run=k,first=seq[0],single=out['single'][0],batch=out['batch'][0],diff=round(out['single'][0]-out['batch'][0],3),digest=out['batch'][1]))
            if k%5==0:print(k,flush=True)
        network.assert_not_called()
    summary={}
    for key in ['single','batch','diff']:
        a=[x[key] for x in rows];summary[key]=dict(median=st.median(a),q1=st.quantiles(a,method='inclusive')[0],q3=st.quantiles(a,method='inclusive')[2])
    summary['wins']=sum(x['diff']>0 for x in rows)
    print(summary)
    return dict(files=ids,summary=summary,runs=rows)
if __name__=='__main__':
    if sys.argv[1:]==['--save']:(root/'speed.json').write_text(json.dumps(run()))
    else:run()

