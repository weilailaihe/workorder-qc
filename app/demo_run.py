import app,engineer,json,os,sys
from pathlib import Path
from gateways import MAIN
from quality import classify
assert sys.argv[1:]==['--live'] and app.cfg() and os.getenv('OPC_URL')==MAIN
d=dict(id=0,note='产品：轴套 批次：YC-045 工序：精加工 不良数：2件 外径 20.00±0.05 mm，实测 20.08 mm。',part='轴套',step='精加工',batch='YC-045',demo=True,kind='尺寸偏差',reason='原表上限20.05，超出0.03毫米，原因待核实。',advice=[])
d['mm']=classify(d['note'],app.rules,'')[2]
f=Path('demo-ai.json')
if f.exists():d=json.loads(f.read_text(encoding='utf8'))
d['related']=engineer.search(d,[])
for q in ['先检查什么才能区分加工偏差与测量误差？','仅靠重新培训并提醒操作员，能防止复发吗？还缺哪项证据？'][len(d['advice']):]:
    ctx=engineer.context(d,d['related'],q)
    a=engineer.generate(ctx)
    d['advice'].append(a);f.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf8')
    print(a['trace'],flush=True)

