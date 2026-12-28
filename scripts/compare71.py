"""Offline post-check of published replies. Missing outputs remain failures."""
import json,sys,random
from pathlib import Path
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'app'))
from guard71 import review
from reports7 import generate
D=root/'docs'
def score():
    data=json.loads((D/'results7.json').read_bytes())
    cases={c['id']:c for c,_ in generate()}
    results={}
    for g in ['audit','reverse','single','legacy']:
        if g=='legacy':
            old=json.loads((D/'review6.json').read_bytes())
            cases.update({c['id']:c for c in old['cases']})
            out={k:x['block'] for r in old['D'] for k,x in r.get('out',{}).items()}
            batch=[(c['id'],c['answer'],out.get(c['id'])) for c in old['cases']]
        else:
            batch=[(r['id'],r['truth'],r['got']) for r in data['reports'] if r['batch'].startswith(g)]
        rows=[]
        for uid,want,got in batch:
            doc=cases[uid]
            warnings=review(doc['docs'][1]['rows'],doc['draft'])
            valid=isinstance(got,list)
            both=sorted(set(got).union(warnings)) if valid else None
            rows.append(dict(id=uid,expected=want,returned=got,flags=sorted(warnings),combined=both))
        def ok(k):
            return sum(r[k]!=None and sorted(r[k])==sorted(r['expected']) for r in rows)
        results[g]=dict(n=len(rows),model=ok('returned'),rules=ok('flags'),combined=ok('combined'),invalid=sum(r['returned']==None for r in rows),rows=rows)
    return results
if __name__=='__main__':
    check=score()
    print({k:{p:x for p,x in v.items() if p!='rows'} for k,v in check.items()})
    if '--write' in sys.argv:(D/'audit71.json').write_text(json.dumps(check,separators=(',',':')),'utf8')
