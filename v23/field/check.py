"""Post-freeze supplemental acceptance, kept separate from the locked trials."""
from pathlib import Path
import sys,subprocess,tempfile,shutil,json,os,hashlib
here=Path(__file__).resolve().parent
src=here.parent
def run(mode='all'):
    with tempfile.TemporaryDirectory()as tmp:
        work=Path(tmp)
        for folder in (src,here):
            for f in folder.iterdir():
                if f.is_file() and f.suffix in ['.js','.cjs','.json','.tpl','.py']:shutil.copyfile(f,work/f.name)
        (work/'private').mkdir()
        if mode in ('all','field'):
            subprocess.run(['node','accept.cjs'],cwd=work,check=True)
        if mode in ('all','replay'):
            for f in ('testexchange.cjs','flow_lab.cjs','pressure.cjs'):
                subprocess.run(['node',f],cwd=work,check=True)
            subprocess.run([sys.executable,'-B','-X','utf8','baseline.py'],cwd=work,check=True)
            q=json.loads((src/'proof/questions.json').read_bytes())
            pred=json.loads((src/'proof/predictions.json').read_bytes())
            assert len(q)==len(pred)==4800
            data=[dict(order=o,answer=p['direct'],review=p['review']) for o,p in zip(q,pred)]
            buf='\n'.join(json.dumps(i,ensure_ascii=False)for i in data).encode()
            r=subprocess.run(['node','infer.cjs'],cwd=work,input=buf,stdout=subprocess.PIPE,check=True)
            got=list(map(json.loads,r.stdout.splitlines()));assert len(got)==len(pred)
            for i,(x,y) in enumerate(zip(got,pred)):
                for k in ('local','code','line','approved','valid','parts','hits','unknown','batches'):assert x[k]==y[k],(i,k)
            print('4800 previously disclosed inputs and replies match for both outputs, sources and scope.')
if __name__=='__main__':
    if not __debug__:raise SystemExit('assertions required')
    run(sys.argv[1]if len(sys.argv)>1 else 'all')
