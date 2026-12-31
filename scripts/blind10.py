"""Frozen evaluation. No online fallback. Prediction receives no answer path."""
import sys
import json
import hashlib
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'app'))
TOTAL = 200


def check(value,reason):
    if not value:
        raise ValueError(reason)


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def packed(value):
    return json.dumps(value,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode('utf-8')


def unique(pairs):
    check(len(pairs)==len(dict(pairs)), 'JSON 字段重复')
    return dict(pairs)


def load(blob):
    return json.loads(blob.decode('utf-8-sig'),object_pairs_hook=unique)


def seal(path,content):
    with path.open('xb') as fp:
        fp.write(content)
    return digest(content)


def guarded():
    def offline(event,args):
        if event in ('socket.connect','socket.getaddrinfo','socket.sendto'):
            raise RuntimeError('盲测禁止联网')
    sys.addaudithook(offline)


def frozen():
    manifest = (ROOT/'freeze10.json').read_bytes()
    files = load(manifest)
    actual = {p.relative_to(ROOT).as_posix() for name in ['app','scripts']
              for p in (ROOT/name).rglob('*.py')}
    check(set(files)==actual,'代码清单变化，请使用原始快照')
    for name,h in files.items():
        check(digest((ROOT/name).read_bytes())==h,'冻结文件有改动 '+name)
    return digest(manifest)


def sets(folder,answers):
    prefix = 'A' if answers else 'Q'
    data, hashes, seen, texts = [], {}, set(), set()
    for n in range(1,11):
        name=f'{prefix}{n:02}.json'
        blob=(folder/name).read_bytes()
        check(len(blob)<2_000_000,'文件过大 '+name)
        hashes[name]=digest(blob)
        try:
            arr=load(blob)
        except ValueError:
            raise ValueError('请检查 JSON 编码或语法 '+name) from None
        check(type(arr)==list and len(arr)==20,name+' 应恰好 20 条')
        count=0
        for i,doc in enumerate(arr,1):
            at=name+' 第'+str(i)+'条'
            check(type(doc)==dict and set(doc)==({'id','gold','reason'} if answers else {'id','rows','draft'}),at+' 字段不符')
            key=doc['id']
            check(type(key)==str and re.fullmatch(f'{n:02}-[A-Za-z0-9]{{4,12}}',key) and key not in seen,at+' 编号错误或重复')
            seen.add(key)
            if answers:
                g=doc['gold']
                check(type(g)==list and all(type(z)==int and 1<=z<=8 for z in g) and g==sorted(set(g)),at+' 段号无效')
                check(type(doc['reason'])==str and doc['reason'].strip(),at+' 缺判据')
                count+=bool(g)
            else:
                from work7 import normalize
                rows,d=doc['rows'],doc['draft']
                check(type(rows)==list and 1<=len(rows)<=12 and all(type(r)==list and len(r)==3 and all(
                    type(x)==str and re.fullmatch(r'(?:0|[1-9][0-9]{0,3})\.[0-9]{3}',x) for x in r) for r in rows),at+' 量值格式错误')
                try:
                    normalize([r+['mm'] for r in rows])
                except ValueError as exc:
                    raise ValueError(at+' '+str(exc)) from None
                check(type(d)==list and len(d)==8 and all(type(s)==str and s.strip() and len(s)<=350 for s in d),at+' 八段文字无效')
                signature=re.sub(r'[\W_]+','',unicodedata.normalize('NFKC',''.join(d))).casefold()
                check(signature and signature not in texts,at+' 报告正文重复')
                texts.add(signature)
            data.append(doc)
        if answers:
            check(count==10,name+' 应含 10 份有风险报告和 10 份正常报告')
    return data,hashes


def commit(q,vault,out):
    code=frozen()
    questions,qhash=sets(q,False)
    labels,ahash=sets(vault,True)
    check({x['id'] for x in questions}=={x['id'] for x in labels},'题目和答案编号集合不一致')
    return seal(out,packed(dict(code=code,questions=qhash,answers=ahash,count=TOTAL)))


def committed(path,h):
    raw=path.read_bytes()
    check(digest(raw)==h,'承诺文件与原摘要不符')
    c=load(raw)
    check(c['code']==frozen() and c['count']==TOTAL,'版本或规模不一致')
    return c


def predict(q,manifest,mhash,out):
    c=committed(manifest,mhash)
    items,sign=sets(q,False)
    check(sign==c['questions'],'题干已改变')
    from review10 import analyze
    predictions=[]
    for item in items:
        a=analyze(item['rows'],item['draft'])
        predictions.append(dict(id=item['id'],risk=a['local'],manual=a['manual'],facts=a['facts']))
    return seal(out,packed(dict(commit=mhash,predictions=predictions)))


def score(vault,manifest,mhash,result,phash,out):
    c=committed(manifest,mhash)
    raw=result.read_bytes()
    check(digest(raw)==phash,'预测与揭晓前保存的摘要不符')
    before=load(raw)
    check(before['commit']==mhash,'预测不属于本次封存')
    labels,sign=sets(vault,True)
    check(sign==c['answers'],'答案与封存摘要不符')
    ps={d['id']:d for d in before['predictions']}
    check(len(ps)==len(before['predictions'])==TOTAL and set(ps)=={d['id'] for d in labels},'预测集合不完整')
    rows=[]
    for d in labels:
        item=ps[d['id']]
        g,p=set(d['gold']),set(item['risk'])
        rows.append(dict(**d,risk=item['risk'],manual=item['manual'],exact=p==g,
                         strictExact=p==g and not item['manual'],miss=sorted(g-p),extra=sorted(p-g)))
    def total(fn):
        return sum(int(fn(set(r['gold']),set(r['risk']),set(r['manual']))) for r in rows)
    counts=dict(reports=len(rows),exact=sum(r['exact'] for r in rows),strictExact=sum(r['strictExact'] for r in rows),
                manual=total(lambda g,p,m:bool(m)),manualOnly=total(lambda g,p,m:bool(m) and not p),
                risk=total(lambda g,p,m:bool(g)),normal=total(lambda g,p,m:not g),
                TP=total(lambda g,p,m:bool(g and p)),TN=total(lambda g,p,m:not g and not p),
                FP=total(lambda g,p,m:not g and bool(p)),FN=total(lambda g,p,m:bool(g) and not p),
                riskNoCorrectSection=total(lambda g,p,m:bool(g) and not (g&p)),
                anyMiss=total(lambda g,p,m:bool(g-p)),anyExtra=total(lambda g,p,m:bool(p-g)),
                unflaggedRiskWithoutManual=total(lambda g,p,m:bool(g) and not p and not m),
                manualNormal=total(lambda g,p,m:not g and bool(m)))
    by_section={}
    for i in range(1,9):
        by_section[f'D{i}']=dict(TP=total(lambda g,p,m:i in g&p),FN=total(lambda g,p,m:i in g-p),
                                 FP=total(lambda g,p,m:i in p-g),manual=total(lambda g,p,m:i in m))
    seal(out,packed(dict(commit=mhash,prediction=phash,counts=counts,section=by_section,rows=rows)))
    return counts


def main(root):
    guarded()
    q=root/'题干'
    record=root/'commit.json'
    result=root/'predictions.json'
    stage=sys.argv[1]
    if stage=='commit':
        v=Path(input('输入个人保管的答案文件夹路径，勿放在题干或项目中 > ').strip().strip('"')).resolve()
        check(not v.is_relative_to(root.resolve()) and not v.is_relative_to(ROOT.resolve()),'答案须单独保管')
        h=commit(q,v,record)
        print('请在对话中单独保存下列封存摘要，题干可以交付。',h)
    elif stage=='predict':
        h=input('粘贴原封存摘要 > ').strip()
        print('预测已写入，请在揭晓前单独保存此摘要',predict(q,record,h,result))
    elif stage=='score':
        h=input('粘贴原封存摘要 > ').strip()
        ph=input('粘贴揭晓前保存的预测摘要 > ').strip()
        v=Path(input('输入原答案文件夹路径 > ').strip().strip('"'))
        print(score(v,record,h,result,ph,root/'score.json'))
    else:
        raise ValueError('commit | predict | score')


if __name__=='__main__':
    try:
        main(Path(sys.argv[2]).resolve())
    except (ValueError,OSError,IndexError,KeyError) as exc:
        print('已停止，不覆盖已有结果。',exc)
        sys.exit(1)
