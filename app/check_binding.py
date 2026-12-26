"""Verify local evidence consistency. Never infers event recognition from HTTP or a coupon."""
import argparse,csv,json,hashlib,datetime as dt,re
from pathlib import Path
from urllib.parse import urlsplit
from gateways import MAIN,YAN
EVENT='b71a9b25-cd68-4632-bc0b-22833e18517a'
def require(flag,msg):
    if not flag:raise ValueError(msg)
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def stamp(s):
    t=dt.datetime.fromisoformat(s)
    require(t.tzinfo is not None,'时间须带时区')
    return t.timestamp()
def check(d,rows=None,proof=None):
    a=d['records']; require(len(a)==2 and [x['case'] for x in a]==['T01','V02'],'须有文字和图文两条不同回执')
    url=a[0]['endpoint'];u=urlsplit(url)
    require(url!=YAN and (url==MAIN or (u.scheme=='https' and (u.hostname or '').endswith('.opencsg.com') and u.path.endswith('/chat/completions') and not (u.username or u.password or u.query or u.fragment or u.port))),'不可核对该端点')
    require(len({x['request_id'] for x in a})==2,'请求尾号重复')
    for x,expected in zip(a,['毛刺','划伤']):
        v=x['usage']
        require(x['endpoint']==url and x['model']==a[0]['model'] and re.fullmatch(r'[A-Za-z0-9._/-]{1,90}',x['model']),'端点或模型不一致')
        require(x['http']==200 and x['finish']=='stop' and x['success'] is True and re.fullmatch(r'[\w-]{6}',x['request_id']) and x['evidence'].strip(),'缺少有效回执')
        require(x['expected']==expected and x['actual']==expected and x['match'] is True,'未通过预期标签检查')
        require(all(type(v[k])==int and v[k]>0 for k in ['prompt_tokens','completion_tokens','total_tokens']) and v['total_tokens']==v['prompt_tokens']+v['completion_tokens'],'用量不一致')
        stamp(x['time'])
    state=dict(event=EVENT,endpoint=url,model=a[0]['model'],technical='2/2',tokens=sum(x['usage']['total_tokens'] for x in a),usage_match=False,files_checked=False,official_acceptance=None,status='缺项目绑定、赛区端点认可和后台用量凭证')
    if rows is None:return state
    require(len(rows)==2,'后台需提供对应的两条脱敏记录')
    for x in a:
        matches=[r for r in rows if r['request_tail']==x['request_id']]
        require(len(matches)==1,'后台记录缺失或重复')
        r=matches[0]
        require(r['model']==x['model'] and r['endpoint']==url and r['project']==rows[0]['project'] and re.fullmatch('[A-Za-z0-9_-]{2,40}',r['project']),'项目代号、端点或模型不一致')
        require(abs(stamp(r['time'])-stamp(x['time']))<=120 and int(r['tokens'])==x['usage']['total_tokens'],'时间或额度不匹配')
    state.update(usage_match=True,status='用量字段匹配，缺项目绑定和赛区端点认可文件')
    if not proof:return state
    p=Path(proof)
    meta=read(p/'index.json')
    require(meta['event']==EVENT and meta['project']==rows[0]['project'] and meta['endpoint']==url,'索引与报名项目或端点不符')
    digests={}
    for key in ['binding','endpoint','usage']:
        b=(p/(key+'.png')).read_bytes()
        digest=hashlib.sha256(b).hexdigest()
        require(len(b)>256 and b.startswith(b'\x89PNG\r\n\x1a\n') and digest not in digests.values(),'凭证格式不对或重复')
        digests[key]=digest
    return state|dict(files_checked=True,fingerprints=digests,status='文件已收齐，须人工核对截图内容、主账号和主办方认定')
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--receipt',default='platform-main.json');ap.add_argument('--usage');ap.add_argument('--proof')
    args=ap.parse_args()
    try:
        if args.proof and not args.usage:raise ValueError('请同时提供用量表')
        rows=list(csv.DictReader(Path(args.usage).read_text(encoding='utf-8-sig').splitlines())) if args.usage else None
        print(json.dumps(check(read(args.receipt),rows,args.proof),ensure_ascii=False,indent=2))
    except (KeyError,TypeError,ValueError,OSError,AttributeError,IndexError,csv.Error) as e:
        raise SystemExit('核验未完成，请检查凭证格式、字段、时间和来源。')

