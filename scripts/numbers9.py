"""Rebuild paired per-sheet results from historical structured responses."""
from pathlib import Path
import statistics as st,json,sys
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'app'))
from reading import truth,judge,parse,RATES
def results():
    data=json.loads((R/'docs/readings.json').read_bytes())['cases']
    methods=[];calls=[];cost={}
    for x in data:
        assert x['truth']==truth(x['n']) and len({x[k]['input_sha'] for k in 'DQT'})==1
    assert len(data)==125
    for k,name in [('D','DeepSeek 常规'),('Q','千问常规'),('T','DeepSeek 深度思考'),('DQ','常规双读＋复算')]:
        a=b=c=held=0
        fee=sum(sum(n*y for n,y in zip(RATES[t],v[t]['usage'])) for v in data for t in k)/125e6
        cost[k]=fee
        time=st.median(max(v[t]['ms'] for t in k) for v in data)/1000
        for x in data:
            pred=[parse(x[t]['out']) for t in k]
            for j,*_,y in x['truth']:
                out=pred[0][j][-1] if len(k)==1 else judge(*[p.get(j) for p in pred])
                a+=out==y;b+=out==y=='外';c+=out=='外' and y!='外';held+=out=='核'
                if x['n']==9 and j=='M02' and len(k)==1:
                    calls.append([name,pred[0][j][2],'超差' if out=='外' else '区间内',x[k]['tail']])
        methods.append([name,f'{a}/1000' if not held else f'{a} 对，{held} 转人工',f'{b}/331',c,('约 ' if held else '')+f'{time:.2f} 秒',f'¥{fee:.5f}'])
    assert [v[2] for v in methods]==['285/331','252/331','331/331','331/331']
    return dict(methods=methods,calls=calls,saving=round(100*(1-cost['DQ']/cost['T']),1))
if __name__=='__main__':
    f=R/'docs/numbers9.json';a=results()
    if '--write' in sys.argv:f.write_text(json.dumps(a,ensure_ascii=False,indent=2),'utf8')
    else:assert json.loads(f.read_bytes())==a
    print(a)
