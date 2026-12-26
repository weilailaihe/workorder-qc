"""Build an offline, read-only evidence ledger from the selected public and synthetic cases."""
from pathlib import Path
from blind import logs
import json
def read(name):return json.loads(Path(name).read_text(encoding="utf-8-sig"))
def ledger():
    rows=[]
    def add(group,x,case,desc):
        u=x['usage']
        rows.append([group,case,x['time'][:19].replace('T',' '),x['request_id'],u['prompt_tokens'],u['completion_tokens'],x.get('ms'),desc])
        assert x['model']=='deepseek-v4.1-flash-1017' and u['total_tokens']==u['prompt_tokens']+u['completion_tokens']
    for x in read('platform-main.json')['records']:
        add('接入测试',x,x['case'],'预期 '+x['expected']+'，返回 '+x['actual']+'。'+x['evidence'])
    for j,x in enumerate(read('demo-ai.json')['advice']):
        add('8D 追问',x['trace'],'YC-045 / '+str(j+1),x['question']+'　'+x['data']['answer'])
    routes=[]
    for j,t in enumerate(logs('external-route.jsonl')):
        add('部件分派',t['trace'],'汽车 '+str(j+1),'、'.join(i['id'] for i in t['rows']))
        routes.extend([[x[k] for k in ['id','expected','baseline','ai']]+[t['trace']['request_id']] for x in t['rows']])
    for n,g in zip(['ref','control','holdout','camera','field','review'],['钣金参照','钣金原图','新增钣金','机位检查','钢板初筛','钢板复核']):
        for x in logs(n+'-main.jsonl'):
            add(g,x,x['case']+' / '+x.get('id',x.get('name','')),x['label']+'。'+x.get('evidence',''))
    assert len(rows)==len(set(x[3] for x in rows))==177 and sum(x[4]+x[5] for x in rows)==60357
    assert round(sum(x[4]*2.2+x[5]*8.8 for x in rows)/1e6,7)==.1707618
    return [rows,routes]
if __name__=='__main__':
    text=Path('audit.tpl').read_text(encoding='utf-8-sig').replace('DATA_JSON',json.dumps(ledger(),ensure_ascii=False).replace('<',r'\u003c'))
    Path('audit.html').write_text(text,encoding='utf8')

