"""Run regression tests against a disposable app copy, with no production credentials."""
from pathlib import Path
import tempfile,subprocess,sys,shutil,os
root=Path(__file__).resolve().parents[1]
tests=['pilot.py','test_visit.py','test_crossline.py','test_local.py','test_site.py',
       'test_camera.py','test_factory.py','test_qc.py','more_tests.py','test_export.py',
       'validate.py','test_steel.py','make_evidence.py','release_test.py','test_transfer.py']
pages='transfer audit desk replay index evidence routing factory pairs trial field visit'.split()
def run():
    if not shutil.which('node'):raise SystemExit('Install Node.js 22 or later to check the browser code.')
    with tempfile.TemporaryDirectory() as td:
        folder=Path(td)/'app'
        shutil.copytree(root/'app',folder,ignore=shutil.ignore_patterns('*.db*','.env*','__pycache__','*.log','*.dpapi','*.key','*.pem','*.sqlite*','*.parquet','*.h5','recall-source.zip','cnc-source.zip','cnc-raw','NEU-CLS','xsdd-original.zip'))
        env=dict(os.environ,LOCALAPPDATA=td,PYTHONUTF8='1',PYTHONDONTWRITEBYTECODE='1')
        for k in list(env):
            if k.startswith(('QC_','OPC_','YANCHENG_','GITHUB_','GH_')) or k=='PYTHONOPTIMIZE':env.pop(k,None)
        log=[]
        for test in tests:
            extra=['--test'] if test=='pilot.py' else []
            txt=subprocess.check_output([sys.executable,'-B','-X','utf8',test,*extra],cwd=folder,env=env,encoding='utf8')
            log.extend(line for line in txt.splitlines() if line.startswith('PASS'))
            print(test,'ok',flush=True)
        for name in pages:
            js="new Function(require('fs').readFileSync(process.argv[1],'utf8').split('<script>')[1].split('</script>')[0])"
            subprocess.run(['node','-e',js,name+'.html'],cwd=folder,env=env,check=True)
        assert (folder/'evidence.html').read_text(encoding='utf8')==(root/'app'/'evidence.html').read_text(encoding='utf8')
        assert len(log)>=94,len(log)
        print(f'{len(log)} checks passed, {len(pages)} scripts parsed')
        if '--report' in sys.argv:
            (root/'docs'/'test-results.txt').write_text('\n'.join(log)+'\n',encoding='utf8')
if __name__=='__main__':run()


