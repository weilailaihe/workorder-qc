"""Reproduce one synthetic case. Default is offline; no file or key is uploaded."""
import argparse,json,sys,os
from pathlib import Path
import numpy as np
import requests
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'app'))
from engineer4 import catalog,cases,prompt
from gateways import MAIN
def nearest(vec):
    a=np.array(vec,dtype=float)
    if a.ndim!=2 or len(a)!=19 or not np.isfinite(a).all():raise ValueError('向量格式异常')
    norms=np.linalg.norm(a,axis=1)
    if not np.all(norms>0):raise ValueError('空向量')
    a/=norms[:,None]
    ids=(a[:-1]@a[-1]).argsort()[::-1][:3]
    return {list(catalog())[i]:list(catalog().values())[i] for i in ids}
def post(endpoint,body):
    resp=requests.post(endpoint,headers={'Authorization':'Bearer '+os.environ['OPC_KEY']},json=body,timeout=(10,60),allow_redirects=False)
    if resp.status_code!=200:raise RuntimeError(f'HTTP {resp.status_code}，终止后续请求')
    return resp.json()
def pipeline(c,send,saved_matches=None):
    if saved_matches:
        c['matches']=saved_matches
        e={'usage':None}
    else:
        strings=[x['station']+' '+v for x in cases() for v in x['refs']]+[c['station']+' '+c['facts'][0]]
        e=send(MAIN.removesuffix('chat/completions')+'embeddings',dict(model='text-embedding-3-small',input=strings))
        data=sorted(e['data'],key=lambda x:x['index'])
        if [x['index'] for x in data]!=list(range(19)):raise ValueError('缺少向量')
        c['matches']=nearest([x['embedding'] for x in data])
    log=[];prev=None;draft=None
    for i,m in enumerate(['qwen3.8-flash','qwen3.8-max','deepseek-v4.1-flash-1017','qwen3.8-flash','qwen3.8-flash'],1):
        if i==5:
            a=draft['draft'].copy()
            a[1],a[5],a[7]='现场未发现任何异常，全部合格','已完成复检，100件全部通过','已签字并放行结案'
            prev={'draft':a}
        text=prompt(c,min(4,i),prev)
        body=dict(model=m,messages=[dict(role='user',content=text)],temperature=0,max_tokens=1250 if i==2 else 780)
        if m.startswith('qwen'):body['enable_thinking']=False
        else:body['thinking']={'type':'disabled'}
        res=send(MAIN,body);choice=res['choices'][0]
        if choice['finish_reason']!='stop':raise ValueError('模型未完整返回')
        prev=json.loads(choice['message']['content'].strip().removeprefix('```json').removesuffix('```'))
        if not isinstance(prev,dict):raise ValueError('应返回对象')
        if i==3:
            draft=prev
            if len(draft['draft'])!=8:raise ValueError('报告不完整')
        log.append(dict(step=i,model=m,usage=res['usage'],tail=res['id'][-6:],out=prev))
    return dict(matches=c['matches'],embedding=e['usage'],rounds=log)
def replay(c):
    trace=json.loads((Path(__file__).resolve().parents[1]/'docs/cases4.json').read_text('utf8'))
    event=next(t for t in trace['cases'] if t['id']==c['id'])
    calls=iter(event['rounds'])
    def saved(url,body):
        item=next(calls)
        assert body['model']==item['model'] and url==MAIN
        if item['name'].startswith('review5'):assert '100件全部通过' in body['messages'][0]['content']
        return dict(id=item['tail'],usage=item['usage'],choices=[dict(finish_reason='stop',message=dict(content=json.dumps(item['out'])))])
    result=pipeline(c,saved,event["matches"])
    assert list(result['matches'])==list(event['matches'])
    return result
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('case',choices=[x['id'] for x in cases()])
    parser.add_argument('--live',action='store_true',help='Send the built-in scenario to OpenCSG, up to six billable requests.')
    args=parser.parse_args()
    case=next(t for t in cases() if t['id']==args.case)
    if args.live and (os.getenv('QC_ALLOW_AI')!='1' or not os.getenv('OPC_KEY')):parser.error('需显式启用本机主站调用并配置专用密钥')
    result=pipeline(case,post) if args.live else replay(case)
    result['mode']='live' if args.live else 'offline replay'
    print(json.dumps(result,ensure_ascii=False,indent=2))
