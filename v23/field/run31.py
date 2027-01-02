from pathlib import Path
import sys,subprocess,tempfile,shutil
a=Path(__file__).resolve().parent
v=a.parent
if not __debug__:raise RuntimeError("assertions disabled")
with tempfile.TemporaryDirectory() as tmp:
    work=Path(tmp)
    for folder in (v,a):
        for f in folder.iterdir():
            if f.is_file() and f.suffix in ['.js','.cjs','.json']:shutil.copyfile(f,work/f.name)
    for key in sys.argv[1:]:
        assert key in ['fresh','play','guardtests','contrast','audit31','fieldops']
        subprocess.run(['node',key+'.cjs',str(v)],cwd=work,check=True)
