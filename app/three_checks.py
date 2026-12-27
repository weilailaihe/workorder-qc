"""Explicit three-feature smoke test. No calls on import. One credential for the configured endpoint only."""
import os,sys,json
from pathlib import Path
from gateways import MAIN,community
def run(path):
    import app,verify_platform,engineer
    if not app.cfg() or not (community() or os.environ.get('OPC_URL')==MAIN):raise ValueError('gateway unavailable')
    if path.exists():raise FileExistsError('choose a new test filename')
    d=verify_platform.run()
    assert len(d['records'])==2 and all(x['success'] for x in d['records'])
    case=dict(id=0,note='轴套外径 20.00±0.05 mm，实测 20.08 mm。',demo=True,kind='尺寸偏差',part='轴套',step='精加工',reason='原表上限20.05，超出0.03毫米，原因待核实。',advice=[])
    case['mm']=app.classify(case['note'],app.rules,'')[2]
    a=engineer.generate(engineer.context(case,engineer.search(case,[]),'先检查什么才能区分加工偏差与测量误差？'))
    d['report']={'case':'R03','trace':a['trace'],'data':a['data']}
    path.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf8')
    print(d['platform'],[(x['case'],x['match'],x['usage']['total_tokens']) for x in d['records']],a['trace']['usage'])
if __name__=='__main__':
    if sys.argv[1:]!=['--live']:raise SystemExit('Use --live for three billable requests with synthetic data')
    run(Path('live-three.json'))

