"""Optional local-only image reader. Two explicit calls, no OCR fallback or storage."""
import base64, io, os, time, re, json
import requests
from PIL import Image, ImageOps
from reading import FORM, MODELS
from gateways import MAIN

def prepare(data):
    if data.get('consent') is not True:
        raise ValueError()
    v=data.get('image')
    if not isinstance(v,str) or len(v)>470000 or not re.fullmatch(r'data:image/(jpeg|png);base64,[A-Za-z0-9+/=]+',v):
        raise ValueError()
    b=base64.b64decode(v.split(',',1)[1],validate=True)
    if len(b)>350000:raise ValueError()
    with Image.open(io.BytesIO(b)) as pic:
        if pic.format not in ['JPEG','PNG'] or pic.width*pic.height>6000000 or getattr(pic,'n_frames',1)!=1:raise ValueError()
        img=ImageOps.exif_transpose(pic).convert('RGB')
        img.thumbnail((1400,1400))
        stream=io.BytesIO()
        img.save(stream,'JPEG',quality=94)
    return 'data:image/jpeg;base64,'+base64.b64encode(stream.getvalue()).decode()

def read_sheet(image):
    if os.getenv('QC_ALLOW_AI')!='1' or os.environ.get('OPC_URL',MAIN)!=MAIN or not os.getenv('OPC_KEY'):raise ValueError()
    key=os.environ['OPC_KEY']
    from concurrent.futures import ThreadPoolExecutor
    def query(m):
        content=[dict(type='text',text=FORM),dict(type='image_url',image_url={'url':image})]
        body=dict(model=MODELS[m],messages=[dict(role='user',content=content)],max_tokens=1250,temperature=0)
        if m=='D':body['thinking']={'type':'disabled'}
        else:body['enable_thinking']=False
        start=time.monotonic()
        r=requests.post(MAIN,headers={'Authorization':'Bearer '+key},json=body,timeout=(10,60),allow_redirects=False)
        if r.status_code!=200:raise ValueError()
        a=r.json();s=a['choices'][0];u=a['usage']
        if s['finish_reason']!='stop':raise ValueError()
        rows=json.loads(s['message']['content'].strip().removeprefix('```json').removeprefix('```').removesuffix('```'))
        if not isinstance(rows,list) or len(rows)!=8 or not all(
            isinstance(v,list) and len(v)==5 and v[0]=='M%02d'%(i+1) and v[4] in ('内','外','边','缺')
            and all(isinstance(x,(str,float,int)) and re.fullmatch(r'(?:[0-9]{1,4}(?:\.[0-9]{1,3})?|[?—-])',str(x)) for x in v[1:4])
            for i,v in enumerate(rows)):raise ValueError()
        return dict(tail=a['id'][-6:],usage=[int(u['prompt_tokens']),int(u['completion_tokens'])],ms=round((time.monotonic()-start)*1000),out=rows)
    with ThreadPoolExecutor(2) as pool:
        return dict(zip('DQ',pool.map(query,'DQ')))

