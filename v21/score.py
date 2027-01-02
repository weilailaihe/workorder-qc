"""Only open truth after frozen predictions. Retain raw teacher labels without post-hoc repair."""
from protocol import *
import time
def metrics(pred,truth):
    assert len(pred)==len(truth)
    good=0;num=0;unsafe=0;pending=0;clear=0;miss=0;defer=0;manual=0;correctManual=0
    errors=[]
    for i,(v,y)in enumerate(zip(pred,truth)):
        ok=type(v)==list and len(v)==3 and all(type(t)==int and t in (0,1) for t in v[:2])and v[2]in ('齐','缺','查')
        good+=int(ok and v==y);miss+=int(not ok)
        unsafe+=int(bool(ok and (v[2]=='齐'and y[2]!='齐' or (v[0]==0 and y[0]==1) or (v[1]==0 and y[1]==1))))
        num+=int(ok and v[:2]==y[:2])
        if y[2]=='查':
            manual+=1;correctManual+=int(ok and v[2]=='查')
        else:
            clear+=1;defer+=int(not ok or v[2]=='查')
        if not ok or v!=y:errors.append(i)
    return dict(n=len(truth),correct=good,numeric=num,unsafe=unsafe,clear=clear,deferred=defer,missing=miss,manual=manual,correctManual=correctManual,errors=errors)
def score(data,y):
    table={k:metrics(x[:100],y[:100]) for k,x in data['result'].items()}
    whole={k:metrics(x,y) for k,x in data['result'].items()if len(x)==len(y)}
    return dict(table=table,all=whole)
if __name__=='__main__':
    r=H/'private/panel'
    seal=get(r/'prediction-commit.json');p=get(r/'predictions.json');a=get(r/'commit.json')
    assert hashdata(a)==seal['input'] and hashdata(p)==seal['prediction']and a['time']<seal['time']
    labels=get(r/'sealed/answers.json');assert hashdata(labels)==a['a']
    report=score(p,labels['targets'])
    save(r/'score.json',dict(**report,opened=time.time()))
    for k,row in report['all'].items():print(k,{t:n for t,n in row.items()if t!='errors'})
