"""Fingerprint the actual accepted training set. Standard library only, zero API calls."""
from sealing import *
from collections import Counter,defaultdict
import unicodedata
def normalized(t):
 return re.sub('[^a-z0-9一-鿿#]','',re.sub(r'\d+','#',unicodedata.normalize('NFKC',t).lower()))
def prepare():
 assert not (F/'freeze.json').exists()
 p=H/'private';data=get(p/'fitrows.json');fit=get(p/'fit.json')
 assert len(data)==fit['unique']>=16000 and fit['fingerprint']==hashdata(data)
 assert len({(k,t) for k,t,y in data})==len(data)
 accepted={}
 for folder in ['train','hard']:
    for z in sorted((p/folder).glob('*.json')):
        a=get(z)
        for (k,y,src,product),t,g,x,b in zip(a['src'],a['items'],a['passed'],a['one'],a['two']):
            if not g:continue
            assert y==x==b
            accepted[(k,t)]=[k,t,y,src,product,z.stem,folder]
 rows=[accepted[k,t]for k,t,y in data];assert [r[:3]for r in rows]==data
 by=Counter((k,y)for k,t,y in data)
 print('verified',len(data),'normalized',len({(k,normalized(t))for k,t,y in data}),min(by.values()),max(by.values()))
 assert not re.search(r'https?://|[a-zA-Z0-9_.-]+@[a-zA-Z0-9_.-]+|1[3-9]\d{9}|sk-\w{12,}',compact(rows))
 save(p/'provenance.json',rows)
 fit.update(provenance=hashdata(rows),normalized=len({(k,normalized(t))for k,t,y in data}))
 save(p/'fit.json',fit)
def check():
 meta=verified()['training'];train=get(F/'provenance.json')
 assert hashdata([x[:3]for x in train])==meta['fingerprint'] and hashdata(train)==meta['provenance']
 qs=get(F/'questions.json');ans=get(F/'answers.json')
 formal=[(q['kind'],q['notes'][a['line']-1]['text'])for q,a in zip(qs,ans)]
 assert not ({x[4]for x in train}&{a['product']for a in ans})
 for name in ('first','second'):
    seen={t['text']for a in get(H/name/'proof/questions.json')for t in a['notes']}
    assert not seen.intersection(t for k,t in formal)
 exact={t for k,t,*_ in train};tm={(k,normalized(t))for k,t,*_ in train}
 assert not exact.intersection(t for k,t in formal)
 print('distinct formal exact and digit-normalized',len(set(formal)),len({(k,normalized(t))for k,t in formal}),'normalized train overlaps',sum((k,normalized(t))in tm for k,t in formal))
if __name__=='__main__':check()
