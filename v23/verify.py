"""Offline evidence checker. No secrets and no dependencies beyond Python 3.10+ and Node 20+."""
from protocol import *
from pathlib import Path
import shutil,tempfile,zipfile,sys,xml.etree.ElementTree as ET
if not __debug__:raise SystemExit('Do not disable assertions.')
def launch(root,name):
    cmd=['node'] if name.endswith('.cjs')else [sys.executable,'-E','-B','-X','utf8']
    res=subprocess.run([*cmd,name],cwd=root,capture_output=True)
    if res.returncode:raise RuntimeError(str(root.name)+'/'+name+' '+res.stderr.decode('utf8','replace')[-680:])
    print(root.name,name,'OK',flush=True)
def facts():
    for folder in [H/'first',H/'second',H]:
        launch(folder,'validate.py');launch(folder,'audit_shift.py')
        s=get(folder/'proof/score.json')
        print('assisted',s['online']['correct'],'local',s['offline']['correct'],'gate failures',[k for k,x in s['gates'].items()if not x])
    assert all(get(H/'proof/score.json')['gates'].values())
    from regress23 import run
    assert run()==get(H/'evidence/development-replay.json')
    from repaired import run as fix
    assert fix()==get(H/'evidence/parser-control.json')
    z=get(H/'evidence/charges.json');data=z['jobs']
    assert len({x[0]for x in data})==len(data)
    assert sum(x[-1]=='ok' for x in data)==1970
    fees=sum((p-cache)*1.1+cache*.02+o*4.4 for _,_,p,o,cache,c in data if c=='ok')/1e6
    assert abs(fees-z['estimated'])<.000001
    for folder in [H/'first',H/'second',H]:
        calls=[x['receipt']for f in ['receipts','shift-attempts']for x in get(folder/('proof/'+f+'.json'))]+get(folder/'proof/authoring.json')['receipts']
        rec={i:(p,o,cache,c)for i,_,p,o,cache,c in data}
        assert all(rec[x['digest']]==(x['input'],x['output'],x['cached'],'ok')for x in calls)
    print('Matched model receipts and token counts')
def flow():
    with tempfile.TemporaryDirectory()as tmp:
        work=Path(tmp);p=work/'private';p.mkdir();e=H/'evidence'
        for f in H.iterdir():
            if f.is_file()and f.suffix in ['.json','.js','.cjs','.py','.tpl']:shutil.copyfile(f,work/f.name)
        shutil.copyfile(e/'excel.json',p/'excel.json')
        for file in ['checks.cjs','safety.cjs','partition.cjs','testflow.cjs','testpilot.cjs','testexchange.cjs','check_service.py','flow_lab.cjs','pressure.cjs','baseline.py','property_lab.py','delta_profile.py']:launch(work,file)
        assert get(p/'matched.json')['symmetricDifference']==0
        assert get(p/'matched.json')['large']==get(e/'matched.json')['large']
        assert get(p/'changes.json')['recovered']==1024
        assert get(p/'property.json')==get(e/'property.json')
        assert all(get(p/n)==get(e/n) for n in ['baseline.json','tasks.json','after.json'] if (p/n).is_file())
        for x,y in zip(get(p/'role_comparison.json'),get(e/'role_comparison.json')):
            assert all(x[k]==y[k]for k in ['type','items','expected','basic','roleAware','product'])
        (p/'experiments').mkdir()
        for x in get(e/'single.json'):save(p/'experiments'/('single-%03d.json'%x['i']),x)
        shutil.copyfile(e/'study.json',p/'study.json')
        launch(work,'four.py')
        a,b=[get(t/'four.json')for t in (p,e)]
        for c in (a,b):c['C'].pop('changeMs')
        assert a==b
        book=H.parent/'docs/v23/benchmark.xlsx'
        if not book.is_file():book=H/'web/benchmark.xlsx'
        with zipfile.ZipFile(book)as fl:
            sheets=[ET.fromstring(fl.read('xl/worksheets/sheet%d.xml'%j))for j in range(1,6)]
            assert sum(len(t.findall('.//{*}f')) for t in sheets)==40303
            assert not any(c.get('t')=='e'for t in sheets for c in t.findall('.//{*}c'))
            assert [int(sheets[0].find(".//{*}c[@r='"+a+"']/{*}v").text)for a in ['D4','E4','F4']]==[126,42,0]
        print('Verified workbook, five sheets, cached totals and 40303 formulas')
if __name__=='__main__':
    if len(sys.argv)==1 or '--field' in sys.argv or '--fresh' in sys.argv:
        subprocess.run([sys.executable,'-B','-X','utf8',str(H/'field/run31.py'),'fresh','guardtests','fieldops','contrast','play'],check=True)
        if '--fresh'in sys.argv:raise SystemExit(0)
    if '--wide' in sys.argv or len(sys.argv)==1:
        for n in ['testlink.cjs','compare23.py','cohort.py','compare_meter.py','wide_build.py']:launch(H,n)
        if '--wide' in sys.argv:raise SystemExit(0)
    if '--field' in sys.argv or len(sys.argv)==1:
        launch(H/'field','build.py')
        launch(H/'field','check.py')
    if '--field' in sys.argv:raise SystemExit(0)
    if '--flow'not in sys.argv:facts()
    if '--scores'not in sys.argv:flow()
    print('Verified offline.')
