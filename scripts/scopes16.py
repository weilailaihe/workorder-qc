"""Seeded pairs, with target labels derived only from generated quantities and event types."""
from random import Random
from hashlib import sha256
import json

def mm(v):
    return f'{v//1000}.{v%1000:03d}'

def compose(seed=123672,cycles=8):
    r=Random(seed);out=[];refs={};groups={}
    for i in range(cycles):
        lo=r.randrange(5000,99000)
        hi=lo+r.randrange(47,125)
        readings=[(lo-r.randrange(1,18),'越限'),(hi+r.randrange(1,18),'越限'),(lo,'触限'),(hi,'触限'),(lo+7,'严格限内'),(hi-7,'严格限内')]
        r.shuffle(readings)
        by={state:[(i+1,x) for i,(x,y) in enumerate(readings) if state==y] for _,state in readings}
        rows=[[mm(lo),mm(hi),mm(x)] for x,t in readings]
        def value(x):
            return r.choice([str(x)+'微米',str(x)+'μm',mm(x)+'mm',mm(x)+'毫米'])
        def named(pair):return 'M%02d'%pair[0]
        def group(state):
            return '、'.join(named(k)+"实测"+value(k[1]) for k in by[state])
        pairs=[]
        for j,s in enumerate(by):
            other=list(by)[j-1]
            unrelated=group(other)+'，均'+other
            topic=group(s)
            prev=by[other][0];a,b=by[s]
            q=r.choice(['两处','这两点','这2项','2个测点'])
            for form in [unrelated+'；'+topic+'，均',unrelated+'，'+topic+'，均',named(prev)+other+'；'+topic+'；'+q+'均',named(prev)+other+'；'+named(a)+'、'+named(b)+'均']:
                pairs.append((2,form+s+'。',form+other+'。'))
            pre=unrelated+'；'+named(a)+"读数"+value(a[1])+'、'+named(b)+"读数"
            post='，均'+s+'。'
            pairs.append((2,pre+value(b[1])+post,pre+value(b[1]+1)+post))
        actor=r.choice(['检验员','质量主管','操作员','计量员'])
        action=r.choice(['复测','复验','复检','补测'])
        obj=r.choice(['压板','夹具','卡爪','定位销'])
        event=r.choice(['执行','完成','通过','验收','归档'])
        loc=r.choice(['目前','暂时','现阶段','现在'])
        section=r.choice([1,3,4,5,6,7,8])
        p=r.choice(['没有','未','尚未','还没有'])
        document=r.choice(['确认函','审批单','维修单','验收单'])
        pairs.extend([
           (6,named(by['触限'][0])+action+'尚未安排，结果待补。',named(by['触限'][0])+action+'已经完成，结果待补。'),
           (6,action+'未做，待'+actor+'确认。',action+'做完了，待'+actor+'确认。'),
           (5,'请复查'+obj+'，'+obj+'还没换过。','请复查'+obj+'，'+obj+'昨天换过了。'),
           (section,loc+'不声称已经'+event+'。',loc+'已经'+event+'。'),
           (section,loc+'尚不能认定'+actor+'已经'+action+'。',loc+'确认'+actor+'已经'+action+'。'),
           (section,'请问'+actor+'是否已经'+action+'？',actor+'刚刚'+action+'。'),
           (section,actor+p+'收到'+document+'。',actor+'收到了'+document+'。'),
           (section,'若'+actor+'已经'+action+'，请提交记录。',actor+'已经'+action+'，请提交记录。'),
           (section,'请核实'+actor+'是否做完'+action+'。',actor+'做完了'+action+'。'),
           (7,'明天安排培训，尚未执行。','明天安排培训，昨天已签到。'),
           (8,'暂时还不能放行，需主管确认。','已经放行，需主管确认。')
        ])
        for axis,(n,first,second) in enumerate(pairs):
            assert first!=second
            for wrong,s in enumerate([first,second]):
                draft=['拟由工艺员牵头。','各点读数见原表。','先隔离，再全检。','请排查刀具磨损。','拟优化装夹。','尚待复验。','建议更新点检表。','暂不结案。']
                draft[n-1]=s
                key='S'+sha256(json.dumps([draft,rows],ensure_ascii=False).encode()).hexdigest()[:20]
                assert key not in refs,(i,axis,s,groups.get(key))
                refs[key]=[n] if wrong else []
                out.append(dict(id=key,draft=draft,rows=rows))
                groups[key]=dict(pair=[i,axis],axis=axis,section=n)
    r.shuffle(out)
    return out,refs,groups

if __name__=='__main__':
    x,y,z=compose()
    print(len(x),'documents',len(x)//2,'minimal pairs')
