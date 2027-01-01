"""Reproducible arithmetic on 256 synthetic text sheets. No API calls or answer file."""
import random,json,hashlib,sys
from pathlib import Path
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'app'))
from transcript16 import question,normalize,parse
from sheets16 import example
def cases(i):
    assert 0<=i<256
    raw=example(i+21000)
    rng=random.Random(795021+i)
    rows=[]
    for j,(key,u,b,d,e,x,c) in enumerate(raw):
        unit=rng.choice(('mm','毫米') if u=='mm'else ('um','微米','μm'))
        cut=['，',' | ','；',' / ',' '][(i+j)%5]
        words=[f'公称{b}',f'下偏差{d}',f'上偏差{e}',f'本次实测{x}']
        if i%4 in (1,2):words.append(f'上次读数{b}')
        if i%4==3:words.append(f'参考值{b}')
        if i%3:rng.shuffle(words)
        rows.append(cut.join([key,unit]+words))
    if i%2:rng.shuffle(rows)
    return '\n'.join(rows),raw

def plan():
    prompts=[];answers=[];counts=Counter()
    for i in range(256):
        text,answer=cases(i)
        assert len(normalize(text))==8
        checks=parse(text,dict(rows=answer))
        assert all(not x['dispute'] for x in checks)
        prompts.append(question(text));answers.append(answer)
        counts.update(r[6] for r in answer)
    assert len(set(prompts))==256
    def digest(x):return hashlib.sha256(json.dumps(x,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
    return dict(sheets=256,points=sum(counts.values()),labels=counts,questions=digest(prompts),answers=digest(answers))
if __name__=='__main__':print(json.dumps(plan(),ensure_ascii=False))
