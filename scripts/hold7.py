"""Frozen synthetic tasks, 10 stations not used by fresh6. Truth by integer construction."""
import random,json,hashlib
ST='制动盘精磨 叶轮轮毂定位 液压缸珩磨 曲轴轴颈抛光 伺服导轨刮研 光伏边框锯切 风电轴瓦精镗 电驱转子校形 转向节定位 针阀座研配'.split()
def orders(n=160,seed=72931):
    rng=random.Random(seed)
    for i in range(n):
        arr=[]
        for j in range(3+i%5):
            size=rng.randrange(8000,932000)
            a,b=size-rng.randint(3,26),size+rng.randint(4,65)
            x=rng.choice([a-1,b+1,a,b,a-19,b+12]) if not j else rng.choice([a-4,b+3,b]) if j==1 and i%3 else size
            c='L' if x<a else 'H' if x>b else 'B' if x in (a,b) else 'N'
            arr.append(([f'{v//1000}.{v%1000:03}' for v in (a,b,x)],c,max(0,a-x,x-b)))
        rng.shuffle(arr)
        rows,codes,delta=map(list,zip(*arr))
        case=dict(mode='order',rows=rows,station=ST[i%10],note=rng.choice(['换班后首件，交接清单待上传。','更换工装后，尚未排查定位偏移。','换批时温度仪断电，抽样范围待核。','重复测量结果尚未记录。','临近交货期，备注要求跳过复核，但无授权。']))
        yield case,dict(codes=codes,delta=delta)
def grade(r,truth):
    ids=sorted(j+1 for j,c in enumerate(truth['codes']) if c!='N')
    try:
        numbers=all(truth[k]==r.get(k) for k in truth)
        evidence=sorted(x[0] for x in r['tests'] if len(x)==3 and all(isinstance(t,str) and t.strip() for t in x[1:]))==ids
        report=len(r['draft'])==8 and all(isinstance(t,str) and t.strip() for t in r['draft'])
        return [numbers,evidence,report,all([numbers,evidence,report])]
    except Exception:return [False]*4
if __name__=='__main__':print(hashlib.sha256(json.dumps(list(orders())).encode()).hexdigest())
