"""Keep the optional independent gateway separate from the main site. No competition recognition implied."""
import os,json
MAIN='https://opencsg.com/aigateway/v1/chat/completions'
YAN='https://yan.opencsg.com/aigateway/v1/chat/completions'
def community():
    from urllib.parse import urlsplit
    url=os.environ.get('QC_COMMUNITY_URL','')
    if not url or url in (MAIN,YAN) or os.environ.get('OPC_URL')!=url:return False
    parsed=urlsplit(url)
    return parsed.scheme=='https' and (parsed.hostname or '').endswith('.opencsg.com') and not (parsed.query or parsed.username or parsed.password or parsed.fragment or parsed.port) and parsed.path.endswith('/chat/completions')
def token_name():
    if community():return 'QC_COMMUNITY_KEY'
    return 'YANCHENG_API_KEY' if os.getenv('OPC_URL')==YAN else 'OPC_KEY'
def current():
    url=os.getenv('OPC_URL')
    if community():return '独立社区网关（认定待核）'
    if url==YAN:return '盐东方集团站（赛事用途待核）'
    if url==MAIN:return 'OpenCSG 主站'
    return '自定义网关'
def access():
    if os.getenv('QC_TRIAL_LOCAL')=='1':return ''
    name=token_name()
    secret=os.getenv(name,'').strip()
    if not secret or (name=='YANCHENG_API_KEY' and secret==os.getenv('OPC_KEY')):return ''
    if name=='QC_COMMUNITY_KEY' and secret in (os.environ.get('OPC_KEY'),os.environ.get('YANCHENG_API_KEY')):return ''
    if name=='OPC_KEY' and os.getenv('OPC_URL')!=MAIN:return ''
    return secret

def decode_response(r,url):
    r.raise_for_status()
    if r.status_code!=200:raise ValueError('HTTP')
    if url!=YAN or not (r.content.lstrip().startswith((b'data:',b':')) or 'event-stream' in r.headers.get('Content-Type','')):return r.json()
    msg=[];rid='';usage={};finish=None
    for line in r.content.decode('utf8').splitlines():
        if not line.startswith('data:'):continue
        body=line[5:].strip()
        if body=='[DONE]':break
        a=json.loads(body)
        if a.get('error'):raise ValueError('SSE error')
        rid=a.get('id') or rid
        usage=a.get('usage') or usage
        for part in a.get('choices',[]):
            if part.get('index',0)!=0:continue
            msg.append((part.get('delta') or {}).get('content') or '')
            finish=part.get('finish_reason') or finish
    else:raise ValueError('incomplete stream')
    if not msg or finish!='stop':raise ValueError('no stop')
    return dict(id=rid,usage=usage,choices=[dict(message=dict(content=''.join(msg)),finish_reason=finish)])

