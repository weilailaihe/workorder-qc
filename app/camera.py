"""Only the GX433724 geometry. Keep the temporal data and labels out of inference."""
from paired import root,load,photos
from light import streak
import cv2,numpy as np,io,json,zipfile,random,base64,time,datetime,os,sys
from gateways import MAIN,decode_response
def aligned(g):
    if g is None or g.shape!=(250,700) or np.percentile(g,99.9)<50:return False
    bw=(g>np.percentile(g,99.9)*.72).astype('uint8')
    for x,y,w,h,area in cv2.connectedComponentsWithStats(bw)[2][1:]:
        if 462<=x<=493 and 180<=y<=196 and 38<=w<=62 and 12<=h<=56 and 450<=area<=2200:return True
    return False
def sample():
    d=json.loads((root/'inspection.json').read_text())
    r=random.Random(94127)
    rows=[x for y in [0,1] for x in r.sample([q for q in d['rows'] if q['y']==y],16)]
    r.shuffle(rows);return rows
def thumb(g):
    return 'data:image/png;base64,'+base64.b64encode(cv2.imencode('.png',g)[1]).decode()
def photo(g):
    # Every request uses identical crop coordinates and scale.
    crop=cv2.resize(g[84:160,350:650],(900,228),interpolation=cv2.INTER_CUBIC)
    return thumb(crop)
def review(g,ref=False):
    from app import requests
    from gateways import access
    if not aligned(g) or not access() or not os.getenv('OPC_MODEL'):raise ValueError()
    prompt='背光钣金件的加强筋局部照片。观察画面中部到右侧，是否有独立于上下两条长反光棱线的短而明亮、横向延伸的细透光裂隙？不要把连续贯穿画面的反光边、点状反光当成裂隙。仅返回JSON对象，kind取值为疑似裂纹、未见明显裂纹、无法判断，evidence用40字以内描述观察依据。只做初筛。'
    picture=photo(g)
    if ref:
        from reference import comparison
        picture=comparison(g)
        prompt='这是同一背光工位的三个横向局部，从上到下由灰色横线分开。已增强局部亮度差。上行是正常件，中行是裂纹件，下行才是待检件。只判断下行。下行深色背景上如存在明显横向连续的浅色亮条，即使短、暗、细或断续，也提示疑似裂纹。如果几乎全黑或只有微弱杂点则未见明显裂纹。不要把灰色分隔线算进去。仅返回JSON对象，kind取值为疑似裂纹、未见明显裂纹、无法判断，evidence用40字以内说明下行与参照图的区别。'
    content=[dict(type='text',text=prompt),dict(type='image_url',image_url=dict(url=picture))]
    body=dict(model=os.environ['OPC_MODEL'],messages=[dict(role='user',content=content)],max_tokens=320,temperature=0,thinking=dict(type='disabled'))
    start=time.monotonic()
    url=os.environ['OPC_URL']
    from gateways import YAN
    if url==YAN:body.update(stream=True)
    rr=requests.post(url,headers={'Authorization':'Bearer '+access()},json=body,timeout=35,allow_redirects=False)
    rr.raise_for_status()
    if rr.status_code!=200:raise ValueError()
    a=decode_response(rr,url);c=a['choices'][0];j=json.loads(c['message']['content'].strip().removeprefix('```json').removesuffix('```'))
    if c.get('finish_reason')!='stop' or not a.get('id') or j.get('kind') not in ['疑似裂纹','未见明显裂纹','无法判断'] or not isinstance(j.get('evidence'),str) or not j['evidence'].strip():raise ValueError()
    return dict(time=datetime.datetime.now().astimezone().isoformat(timespec='seconds'),gateway=url,http=200,model=body['model'],request_id=str(a['id'])[-6:],finish='stop',label=j['kind'],pred=int(j['kind']=='疑似裂纹'),evidence=j['evidence'][:180],usage={k:a['usage'][k] for k in ['prompt_tokens','completion_tokens','total_tokens']},ms=round((time.monotonic()-start)*1000))
def audit():
    p=root/'camera-main.jsonl'
    return [json.loads(l) for l in p.read_text(encoding='utf8').splitlines()] if p.exists() else []
def run(live):
    sel=sample();prev=audit()
    if live:
        import app
        with zipfile.ZipFile(root/'pairs.zip') as z:
            for i,x in enumerate(sel):
                if i<len(prev):
                    assert prev[i]['id']==x['id'];continue
                g=photos(x['id'],z)[1]
                if not aligned(g):raise ValueError('unaligned '+x['id'])
                d=dict(case='M%02d'%(i+1),id=x['id'],y=x['y'],**review(g))
                with (root/'camera-main.jsonl').open('a',encoding='utf8') as out:out.write(json.dumps(d,ensure_ascii=False)+'\n')
                print(d['case'],d['label'],d['ms'],flush=True)
    a=audit()
    print('actual',len(a),'tp',sum(x['y']*x['pred'] for x in a),'fp',sum((1-x['y'])*x['pred'] for x in a),'unclear',sum(x['label']=='无法判断' for x in a))
    print([sum(x['usage'][k] for x in a) for k in ('prompt_tokens','completion_tokens','total_tokens')])
if __name__=='__main__':run(sys.argv[1:]==['--live-main'])

