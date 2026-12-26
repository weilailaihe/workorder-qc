from pathlib import Path
import json, time,requests,hashlib,struct,zlib,threading,sys,concurrent.futures
sha='d60581d6a3ab6015dcc5488c3d76112bb8e1bcb1'
root=Path('cnc-raw')
root.mkdir(exist_ok=True)
tree=json.loads(Path('cnc-tree.json').read_text())
assert tree['sha']==sha
wanted={a['path']:a for a in tree['tree'] if a['path'].endswith('.h5') and a['path'].split('/')[2] in 'OP01 OP02 OP04 OP07 OP10'.split()}
def save(name,b):
    assert len(b)==wanted[name]['size'] and hashlib.sha1(b'blob %d\0'%len(b)+b).hexdigest()==wanted[name]['sha']
    (root/(Path(name).parent.name+'_'+Path(name).name)).write_bytes(b)
def partial():
    with Path('cnc-source.zip').open('rb') as f:
        while True:
            b=f.read(30)
            if len(b)<30 or b[:4]!=b'PK\x03\x04':break
            method=struct.unpack_from('<H',b,8)[0];size=struct.unpack_from('<I',b,18)[0];n,e=struct.unpack_from('<HH',b,26)
            name=f.read(n).decode().partition('/')[2];f.read(e);data=f.read(size)
            if len(data)<size:break
            if name in wanted:save(name,zlib.decompress(data,-15) if method==8 else data)
thread=threading.local()
def get(name):
    if not hasattr(thread,'s'):thread.s=requests.Session()
    if (root/(Path(name).parent.name+'_'+Path(name).name)).exists():return
    for i in range(3):
        try:
            r=thread.s.get('https://raw.githubusercontent.com/boschresearch/CNC_Machining/'+sha+'/'+name,timeout=(12,25))
            r.raise_for_status();save(name,r.content);return
        except Exception as e:
            if i==2: print(name,type(e).__name__,flush=True)
            time.sleep(1+i)
if __name__=='__main__':
    if Path('cnc-source.zip').exists():partial()
    print('cached',len(list(root.glob('*.h5'))),flush=True)
    if '--download' in sys.argv:
        with concurrent.futures.ThreadPoolExecutor(10) as pool:
            for j,_ in enumerate(pool.map(get,sorted(wanted,key=lambda x:(x.split('/')[2]!='OP07',x.split('/')[2]!='OP01',x)))):
                if j%60==0:print(j,len(list(root.glob('*.h5'))),flush=True)
    print('total',len(list(root.glob('*.h5'))),flush=True)

