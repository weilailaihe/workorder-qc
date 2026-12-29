"""No training, tuning or threshold selection. Evaluate unused PatchCore normal subset."""
from screen81 import *
def validate(source,weights):
    known={item['sha'] for item in json.loads((D/'screen81.json').read_bytes())}
    net=load_model(weights)
    model=json.loads((D.parent/'scripts'/'linear81.json').read_bytes())
    output=[];seen=set()
    with zipfile.ZipFile(source) as z:
        paths=sorted(n for n in z.namelist() if '/train/PatchCore/' in n and n.endswith('.jpg'))
        for start in range(0,len(paths),10):
            cases=[]
            for name in paths[start:start+10]:
                raw=z.read(name);sha=hashlib.sha256(raw).hexdigest()
                if sha in known or sha in seen:
                    output.append(dict(sha=sha,guess=-2));continue
                seen.add(sha)
                try:cases.append((sha,roi(raw),analyze(raw)))
                except ValueError:output.append(dict(sha=sha,guess=-1))
            if cases:
                a=np.hstack([np.array([d[2][0] for d in cases]),extract(net,[d[1] for d in cases],(224,672))])
                b=np.hstack([extract(net,[d[2][i] for d in cases],sz) for i,sz in enumerate([(160,480),(160,160),(192,192)],1)])
                p,q,g=infer(model,a,b)
                output.extend(dict(sha=c[0],guess=int(z0),pull=float(p0),cut=float(q0)) for c,p0,q0,z0 in zip(cases,p,q,g))
            print(start,flush=True)
    from collections import Counter
    print(Counter(r['guess'] for r in output))
    (D/'holdout81.json').write_text(json.dumps(output,separators=(',',':')),'utf8')
if __name__=='__main__':validate(*sys.argv[1:])
