"""No network: apply missing-output retry policy to both directions of a fixed set.
These are paired historical outputs, not a new model run or an independent test.
"""
from pathlib import Path
import sys,json
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'app'))
from batch71 import audit_group
from reports7 import batches,generate
D=root/'docs'
def run():
    results=json.loads((D/'results7.json').read_bytes())
    gold={c['id']:t for c,t in generate()}
    replies={}
    for r in results['reports']:
        replies.setdefault(r['batch'],{})[r['id']]={'block':r['got']}
    groups=dict(batches())
    def evaluate(direction,swap):
        calls=[];records=[]
        for k,g in groups.items():
            if not k.startswith(direction):continue
            other=swap+k[len(direction):]
            def respond(payload):
                key=k if payload==groups[k] else other
                assert payload==groups[key]
                calls.append(key)
                return replies[key]
            records.extend(audit_group(g,respond))
        used=[t for t in results['usage'] if t['task'] in calls]
        assert len(records)==len(gold)==200
        return dict(n=len(records),batches=len(calls),missing=sum(r['block']==None for r in records),exact=sum(r['block']==gold[r['id']] for r in records),groups=calls,records=records,
                    requests=len(used),estimate=round(sum(t.get('yuan',0) for t in used),6))
    return [evaluate('audit','reverse'),evaluate('reverse','audit')]
if __name__=='__main__':
    output=run()
    for a in output:print({k:v for k,v in a.items() if k not in ('groups','records')})
    path=D/'retry71.json'
    if '--write' in sys.argv:path.write_text(json.dumps(output,separators=(',',':')),'utf8')
    else:assert json.loads(path.read_bytes())==output
