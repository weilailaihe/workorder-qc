"""Optional inspector-only check, no order mutation and no auto-release."""
from measurement16 import compare, INSTRUCTION, identify, read_point, decide
from proof91 import validate
from flow5 import Stop
import base64,io,hashlib

def table(records):
    return [[r['point'],'mm',r['nominal'],'-'+r['minus'],'+'+r['plus'],r['measured']] for r in validate(records)]

def prepare_image(src):
    from PIL import Image
    try:
        b=base64.b64decode(src, validate=True)
        if not 1<=len(b)<=345000:raise ValueError
        with Image.open(io.BytesIO(b)) as im:
            if im.format not in ('JPEG','PNG') or im.width*im.height>4000000 or im.width<24 or im.height<24:raise ValueError
            mime=im.format.lower()
            im.verify()
    except Exception:raise Stop('图片不可用。请使用 345 KB 以内的 PNG 或 JPEG。')
    return 'data:image/'+mime+';base64,'+src

def inspect_form(p,request_model=None):
    if not isinstance(p,dict):raise ValueError
    original=table(p.get('records'))
    for item in original:read_point(item)
    band=p.get('band',3)
    if type(band)!=int or not 0<=band<=100:raise ValueError
    receipts=[]
    if p.get('mode')=='offline':
        sources=p['copies']
    elif p.get('mode')=='assisted':
        if p.get('consent') is not True or not request_model:raise PermissionError
        if p.get('policy') not in ('check','dual','single'):raise ValueError
        if not isinstance(p.get('image'),str):raise ValueError
        picture=prepare_image(p['image'])
        sources=[]
        def read(which):
            try:
                answer,t=request_model(which,INSTRUCTION,830,picture)
            except Stop:raise
            except Exception:raise Stop('未完成读表，请检查网关用量并手工复核。')
            receipts.append({k:t.get(k) for k in ('model','at','usage','tail','ms','yuan')})
            rows=answer.get('rows') if isinstance(answer,dict) else None
            # Return only validated measurement columns. Never echo arbitrary model text.
            safe=[]
            for key,r in identify(rows).items():
                try:read_point(r)
                except ValueError:continue
                safe.append(r[:6])
            sources.append(safe)
        read('Q')
        first=compare(sources,original,band)
        high=(first['conflict'] or first['needsRetest'] or any(x['near'] for x in first['points']) or any(x['critical']=='1' for x in p['records']))
        if p['policy']=='dual' or (p['policy']=='check' and high):read('D')
    else:raise ValueError
    result=compare(sources,original,band)
    result['receipts']=receipts
    result['reads']=len(sources)
    result['evidence']='量具原件作为复算依据，抄件不得覆盖。请独立核实工件、图纸及来源链。'
    return result
