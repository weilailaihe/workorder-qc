"""Offline two-pass evaluation. The inference step receives no label file."""
import hashlib,json,sys,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'app'))
def read(p):
    a=json.loads(Path(p).read_bytes())
    if not isinstance(a,list) or not a:raise ValueError('需要非空数组')
    if any(not isinstance(e,dict) or not re.fullmatch('[a-zA-Z0-9_-]{1,32}',e.get('id','')) for e in a):raise ValueError('代号异常')
    if len(set(e['id'] for e in a))!=len(a):raise ValueError('编号重复')
    return a
def infer(p,out):
    from claims92 import review
    from work8 import normalize
    rows=[];seen=set()
    for e in read(p):
        if set(e)=={'id','rows','draft'}:
            kind='report'
            evidence=normalize([r+['mm'] for r in e['rows']])
            if not isinstance(e['draft'],list) or any(type(x)!=str or not x.strip() or len(x)>350 for x in e['draft']) or len(e['draft'])!=8:raise ValueError('需要八段')
            raw=json.dumps([evidence,e['draft']],ensure_ascii=False).encode()
            result=sorted(review(evidence,e['draft']))
        elif set(e)=={'id','image'}:
            kind='photo'
            from photo91 import parse_photo
            base=Path(p).resolve().parent;f=(base/e['image']).resolve()
            if not f.is_relative_to(base) or f.suffix.lower() not in ('.jpg','.jpeg','.png') or f.stat().st_size>350000:raise ValueError('图片不符')
            raw=f.read_bytes();result=parse_photo(raw)['rows'] or None
        else:raise ValueError('输入仅允许题干，不得附带答案')
        digest=hashlib.sha256(raw).hexdigest()
        if digest in seen:raise ValueError('重复题干')
        seen.add(digest);rows.append(dict(id=e['id'],kind=kind,fingerprint=digest,result=result))
    with Path(out).open('x',encoding='utf8') as f:json.dump(rows,f,ensure_ascii=False,indent=2)
    print('预测文件 SHA256',hashlib.sha256(Path(out).read_bytes()).hexdigest())
def score(p,q):
    preds=read(p);gold={e['id']:e['gold'] for e in read(q)}
    if set(gold)!={e['id'] for e in preds}:raise ValueError('答案编号不符')
    res={'reports':0,'exact':0,'missed':0,'extra':0,'photos':0,'read':0,'held':0,'wrong':0,'requiredHold':0,'correctHold':0}
    res.update(risky=0,riskyExact=0,missedSections=0,extraSections=0,clean=0,cleanFlagged=0)
    for e in preds:
        g=gold[e['id']];y=e['result']
        if e['kind']=='report':
            if not isinstance(g,list) or any(type(i)!=int or not 1<=i<=8 for i in g) or sorted(set(g))!=g:raise ValueError('风险段号须递增且不重复')
            res['risky']+=bool(g)
            res['clean']+=not g
            res['riskyExact']+=bool(g) and y==g
            res['cleanFlagged']+=bool(y) and not g
            res['missedSections']+=len(set(g)-set(y))
            res['extraSections']+=len(set(y)-set(g))
            res['reports']+=1;res['exact']+=g==y;res['missed']+=bool(set(g)-set(y));res['extra']+=bool(set(y)-set(g))
        elif e['kind']=='photo':
            if g is not None and (not isinstance(g,list) or len(g)!=4 or any(len(r)!=3 or not all(re.fullmatch(r'\d+\.\d{3}',v) for v in r) for r in g)):raise ValueError('照片答案须四行三列')
            res['photos']+=1;res['held']+=y is None;res['requiredHold']+=g is None;res['correctHold']+=y is None and g is None
            res['read']+=y is not None and g==y;res['wrong']+=y is not None and y!=g
        else:raise ValueError('题型异常')
    print(json.dumps(res,indent=2));return res
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
if __name__=='__main__':
    args=sys.argv[1:]
    if len(args)==2 and args[0]=='seal':
        print(sha(args[1]))
    elif len(args)==3 and args[0]=='infer':
        infer(args[1],args[2])
    elif len(args)==5 and args[0]=='score':
        if sha(args[1])!=args[3] or sha(args[2])!=args[4]:raise SystemExit('文件与事先交换的摘要不符，拒绝评分')
        score(args[1],args[2])
    else:raise SystemExit('seal gold.json | infer input.json pred.json | score pred.json gold.json PRED_SHA GOLD_SHA')
