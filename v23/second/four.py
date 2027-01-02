"""Match four workflows by keys. Shared model responses are charged once."""
from protocol import *
from collections import Counter
import time,copy
from alternative import delta,score
from baseline import run
P=H/'private'
def compare(full=False):
 before,prior,excel,product=[get(P/f'{n}.json')for n in ['baseline','tasks','excel','actualSmall']]
 lookup={json.dumps(r[0].split('/'),ensure_ascii=False,separators=(',',':')):r[2]for r in excel['parts']if r[1]}
 script=run(before);ref=dict(script[1]);D=dict(product['parts'])
 assert excel['first']==excel['rows']==[[126,42,0],[18,7,9,5,3,0]]and excel['cutoff3'][0]==[3,1,0] and lookup==ref==D
 assert len({(x['lot'],x['part'],x['role']) for x in prior})==168
 after=copy.deepcopy(before);after['doc']['rows'][0]['event']='20.004';save(P/'after.json',after)
 t=time.perf_counter();control=delta(before,prior,after)
 sec=round((time.perf_counter()-t)*1000,2)
 def retired(state):
    return {(x['lot'],x['part'],x['role'])for x in state if x['status']=='重开'}
 expected={('L2000','P-0001',k)for k in ['检验','工艺','主管']}
 c=retired(control['tasks']);d=retired(product['edited'])
 assert expected==d and c==d|{('L2000','P-0001','仓库')}
 res=dict(rows=10000,parts=42,tasks=168,baseDifferences=[0,0,0,0],C=dict(reopened=len(c),unneeded=len(c-expected),wronglyKept=len(expected-c),changeMs=sec),D=dict(reopened=len(d),unneeded=len(d-expected),wronglyKept=len(expected-d)),spreadsheet=excel['rows'],probe=excel['cutoff3'])
 if full:
    shared=[get(i)for i in sorted((P/'experiments').glob('single-*.json'))]
    res['B_and_C']=score(shared);res['D_text']=get(P/'study.json')['guard']
    save(P/'single.json',shared)
    save(P/'four.json',res)
 return res
if __name__=='__main__':print(compare((P/'study.json').exists()))
