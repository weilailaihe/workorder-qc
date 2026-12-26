"""Read fixed Bosch CNC Machining HDF5 data only. Dataset CC BY 4.0. No training here."""
import h5py,numpy as np,json,hashlib,io,zipfile
from pathlib import Path
from get_cnc import root,sha,wanted
def features(x):
    x=x.astype('float64');x-=x.mean(axis=0)
    def rms(a):return np.sqrt(np.mean(a*a,axis=0))
    z=np.vstack([x.T,np.linalg.norm(x,axis=1)]).T
    z[:,3]-=z[:,3].mean()
    g=z[:len(z)//512*512].reshape(-1,512,4)
    amp=np.sqrt(np.mean(g*g,axis=1))
    band=(abs(np.fft.rfft(g*np.hanning(512)[None,:,None],axis=1)[:,1:,:])**2).reshape(len(g),16,16,4).mean(2)
    power=band.mean(0)
    scale=rms(z)+1e-10
    # No process length, label, device or time in this vector.
    a=np.r_[scale,rms(np.diff(z,axis=0)),np.abs(z).max(0)/scale,((z/scale)**4).mean(0),
        np.percentile(amp,[10,50,90,99],axis=0).flatten(),amp.std(0)/(amp.mean(0)+1e-8),
        power.flatten(),(power/(power.sum(0)+1e-8)).flatten(),
        (np.percentile(band,95,axis=0)/(power+1e-8)).flatten()]
    return np.log(a+1e-9).round(6).tolist()
def build(extra=False):
    rows=[];z=zipfile.ZipFile('cnc-source.zip') if zipfile.is_zipfile('cnc-source.zip') else None
    if extra:
        from get_cnc import tree
        entries={a['path']:a for a in tree['tree'] if a['path'].endswith('.h5') and a['path'] not in wanted}
    else:entries=wanted
    for name,item in sorted(entries.items()):
        _,m,op,lab,k=name.split('/')
        b=(root/(lab+'_'+k)).read_bytes() if (root/(lab+'_'+k)).exists() else z.read('CNC_Machining-'+sha+'/'+name)
        assert hashlib.sha1(b'blob %d\0'%len(b)+b).hexdigest()==item['sha']
        with h5py.File(io.BytesIO(b),'r') as f:
            assert isinstance(f.get('vibration_data',getlink=True),h5py.HardLink)
            x=f['vibration_data'][:]
        assert x.ndim==2 and x.shape[1]==3 and len(x)>=1024 and np.isfinite(x).all()
        rows.append(dict(id=lab+'/'+k,m=m,op=op,y=int(lab=='bad'),hash=hashlib.sha256(x.astype('<f8').tobytes()).hexdigest(),x=features(x)))
    assert len(rows)==(1018 if extra else 684)
    Path('cnc-extra.json' if extra else 'cnc-features.json').write_text(json.dumps(rows,separators=(',',':')),encoding='utf8')
if __name__=='__main__':
    import sys
    build('--extra' in sys.argv)

