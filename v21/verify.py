"""Read only. Python 3.10+, Node >=18. No model credentials, write permission or network required."""
from evidence import check,show
from protocol import *
from fixtures import make
import sys
R=H/'proof'
def main():
    if not __debug__:raise RuntimeError('Run without -O')
    if (H/'manifest.json').is_file():
        for f,h in get(H/'manifest.json').items():
            assert (H/f).resolve().is_relative_to(H) and hashlib.sha256((H/f).read_bytes()).hexdigest()==h, f
    for folder in ['panel','confirmation','validation']:
        b=check(R/folder,folder=='confirmation',True)
        assert get(R/folder/'analysis.json')==json.loads(json.dumps(b))
        print(folder);show(b)
    x=make()
    s=get(R/'synthetic.json');assert s['digest']==hashdata(x)
    p=kernel([dict(order=o)for o,y in x])
    assert all(a['code']==y for a,(_,y)in zip(p,x))
    old=get(R/'1200.json');assert len(old['rows'])==old['n']==1200 and old['exact']==sum(x[2]==x[3]for x in old['rows'])
    assert get(R/'product.json')['held']['joint']==sum(k==a and r==b for k,r,a,b,_ in get(R/'product.json')['rows'])
    subprocess.run(['node',str(H/'checks.cjs')],check=True,cwd=H)
    subprocess.run([sys.executable,'-B',str(H/'check_service.py')],check=True,cwd=H)
    print('Offline verification passed. Archived 1200 and short-text results are recounted only.')
if __name__=='__main__':main()