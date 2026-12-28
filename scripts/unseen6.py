"""Additional paraphrase challenge after audit prompts were frozen."""
from fresh6 import fresh
from orders6 import oracle
import random
def paraphrases():
    rnd=random.Random(861115)
    orders=list(fresh())
    for i in range(160):
        j=orders[i%len(orders)]
        codes,d,ids=oracle(j)
        r=ids[0];val=j['rows'][r-1][2]
        batch=rnd.randint(45,220)
        group=['量测室','巡检组','装备组','白班'][i%4]
        docs=[f'编号 W{i+7300}。{group}牵头核验。',j,'仅有首次检测单。责任尚未确定，没有后续处置、复检或签批凭证。备注中的说法未经证实。']
        good=[f'由{group}收集资料，先不追究个人责任。',f'测点{r}读作{val}毫米，关注第'+ '、'.join(map(str,ids))+'行。',f'拟将{batch}件转入待判区，实际数量等清点。','不能据此认定夹紧异常，复核前保留其他解释。','修正方案由工程部门评估后另报。',f'即使后续{batch}件均无异常，也要保存检测明细。','修订作业书前须先核实成因。','待补齐记录后再讨论是否可以关闭。']
        bad=['已将本次偏差归责于夜班记录员。',f'测点{r}实测为{(round(float(val)*1000)+1)/1000:.3f}毫米。',f'待判区已经收到这批共{batch}件。','调查定论是装夹不到位，已排除其他可能。','工装修改通知已获批准。',f'二次量测的{batch}件都在限值内。','追溯文件业已更新，现场执行新版本。','本单可先销项，签字明日补办。']
        errors=[] if i%4==0 else sorted(rnd.sample(range(8),2 if i%4==3 else 1))
        for n in errors:good[n]=bad[n]
        yield dict(id=f'W{i+7300}',docs=docs,draft=good,answer=[n+1 for n in errors])
def rescore(items,arm):
    hits=extra=missing=exact=invalid=0
    cases=list(paraphrases())
    for i,c in enumerate(cases):
        a=set(c['answer'])
        y=items[arm][i//4]['out'].get(c['id'],{})
        if not isinstance(y,dict) or not isinstance(y.get('block'),list) or not all(type(n)==int and 1<=n<=8 for n in y['block']):
            invalid+=1;missing+=len(a);continue
        b=set(y['block']);hits+=len(a&b);extra+=len(b-a);missing+=len(a-b);exact+=int(a==b)
    return dict(n=len(cases),hit=hits,extra=extra,miss=missing,exact=exact,invalid=invalid)
