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
            proc=subprocess.run(['node','audit31.cjs',str(src)],cwd=work,stdout=subprocess.PIPE,check=True)
            replay=[json.loads(line[7:])for line in proc.stdout.decode('utf8').splitlines() if line.startswith('REPLAY ')]
            assert len(replay)==3
            assert replay==json.loads((here/'replay31.json').read_bytes())
            for row in replay:
                assert row['local']['danger']==row['code']['danger']==0
                assert row['retained']==row['oldN']
                print('Current overlay vs archived replies',row['folder'],row['local']['yes'],row['code']['yes'],row['retained'])
            print('Three rounds verified without changing archived predictions.')
if __name__=='__main__':
    if not __debug__:raise SystemExit('assertions required')
    run(sys.argv[1]if len(sys.argv)>1 else 'all')
