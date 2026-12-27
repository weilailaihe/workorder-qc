"""Verify exact numeric transcription before classification. No model calls."""
import sys,json,hashlib,statistics
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'app'))
from routing import rows,escalate,PROMPT
from reading import RATES
def verdict(x):
    if not x:return '?'
    n,l,h,t=x
    return '外' if t<l or t>h else '边' if t in (l,h) else '内'
def score(cards):
    n=0;stats={}
    for method in ['O','Q','D','DQ','smart']:
        hits=bad=hold=fn=fp=good=coincident=extra=0
        cost=0;dur=[]
        for c in cards:
            a=c['layout'];tr=rows(c['raw'],a)
            d,q,o=[rows(c[m]['out'],a) for m in 'DQO']
            e=escalate(c['O']['out'],c['Q']['out'],a)
            use='QD' if method=='smart' and e else 'Q' if method=='smart' else method
            extra+=e
            for m in use:
                if m!='O':cost+=sum(a*b for a,b in zip(c[m]['usage'],RATES[m]))/1e6
            dur.append((c['O']['ms'] if method=='smart' else 0)+(sum if method=='smart' else max)([c[m]['ms'] for m in use]))
            for t,x,y,z in zip(tr,d,q,o):
                v={'O':z,'D':x,'Q':y,'DQ':x if x==y else None,'smart':y if not e or x==y else None}[method]
                if not v:hold+=1;continue
                if v==t:good+=1
                else:bad+=1
                if t and verdict(t)=='外' and verdict(v)=='外':hits+=1
                if t and verdict(t)=='外' and verdict(v)=='内':fn+=1
                if t and verdict(t)!='外' and verdict(v)=='外':fp+=1
                if not t:coincident+=1
        stats[method]=dict(good=good,bad=bad,hold=hold,critical=fn,hits=hits,fp=fp,filled=coincident,fee=round(cost,7),ms=round(statistics.median(dur)))
    return dict(results=stats,extra=extra,count=len(cards),out=sum(verdict(x)=='外' for c in cards for x in rows(c['raw'],c['layout'])),missing=sum(not x for c in cards for x in rows(c['raw'],c['layout'])))
def pack():
    cards=json.loads(Path('truth.json').read_text(encoding='utf8'))
    ocr=json.loads(Path('ocr.json').read_text())
    log=[json.loads(x) for x in Path('usage.jsonl').read_text(encoding='utf8').splitlines()]
    live={x['name']:x for x in log if 'out' in x}
    for i,c in enumerate(cards):
        img=Path('cards',c['id']+'.jpg').read_bytes()
        assert hashlib.sha256(img).hexdigest()==c['sha']
        c['O']=ocr[i]
        for m in 'DQ':
            t=live[f'cards/{i}/{m}']
            assert t['input_sha']==hashlib.sha256(PROMPT.encode()+img).hexdigest() and t['finish']=='stop'
            c[m]={k:t[k] for k in ('at','ms','usage','tail','input_sha','out')}
    result=dict(cards=cards,**score(cards))
    (root/'docs/round3.json').write_text(json.dumps(result,ensure_ascii=False,separators=(',',':')),encoding='utf8')
def verify():
    data=json.loads((root/'docs/round3.json').read_text(encoding='utf8'))
    cards=data['cards']
    assert len(cards)==72 and len(set(c['id'] for c in cards))==72
    assert all(c['D']['input_sha']==c['Q']['input_sha'] and c['O']['id']==c['id'] for c in cards)
    assert len(set(c[m]['tail'] for c in cards for m in 'DQ'))==144
    for c in cards:
        p=root/'docs'/(c['id']+'.jpg')
        if p.is_file():assert hashlib.sha256(PROMPT.encode()+p.read_bytes()).hexdigest()==c['D']['input_sha']
    assert score(cards)=={k:v for k,v in data.items() if k!='cards'}
    print(score(cards))
    print('tokens',sum(sum(c[m]['usage']) for c in cards for m in 'DQ'))
    for g in dict.fromkeys(x['group'] for x in cards):
        sub=score([c for c in cards if c['group']==g]);print(g,sub['extra'],*[x['bad'] for x in sub['results'].values()])
if __name__=='__main__':
    if '--pack' in sys.argv:pack()
    verify()

