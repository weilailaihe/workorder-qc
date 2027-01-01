"""Ground distance, row membership, hypothetical motion and obligations.
These validators operate on closed propositions only. Elliptical evidence
remains a human question if the reference or action cannot be resolved.
"""
from fractions import Fraction
import re
from statistics import median
from equations16 import (Input,Check,Miss,demand,attempt,ids,fmt,amount,arith,axis,parts,state,RETEST,EDGE,COUNTERS,OBS,UP,DOWN,sign)

OPEN_END='头 开头 首 最前 第一 起始'
CLOSE_END='收尾 最后 尾 末 末尾 最末 结尾'
CLASS_OUT='真正越限 真跑出去 跑出去 越限 越界 超界 超限 出界 出带 超出界限 在带外 带外 跑到外面 在外面'
CLASS_EDGE='贴边 贴着 触边 触限 碰线 压线 卡线 到线 踩线'
CLASS_IN='严格限内 严格落在里面 落在里面 带内 限内 公差内 落在带内'
UPPER='顶线 顶 上端 上边界 上限 上线 上沿 上边 上端点'
LOWER='底线 底 下端 下边界 下限 下线 下沿 下边 下端点'
REF='中点 正中间 中间 中心 公差中心 正中心 带中央'
TOWARD='上 增大 增加 增 加 长 高 正'
AWAY='下 减小 减少 减 缩 短 低 负'

def qualifier(q,side):
    if side and side!='第一':
        q.pop('那 这')
        if q.s.startswith(('一','1')) and q.s[1:2] in tuple('件笔处行个点项'):
            q.s=q.s[1:]
    q.pop(COUNTERS+' 笔 号')

def refset(P,q):
    """Parse mixed ordinal lists, intervals and ellipsis of repeated units."""
    # Delimited ranges never imply decimal arithmetic.
    span=q.s
    group=[]
    while q.s:
        old=q.s
        u=q.pop(OPEN_END+' '+CLOSE_END)
        if u and not (u=='第一' and q.s.startswith(('十','百'))):
            z=P[0] if u in OPEN_END.split() else P[-1]
            qualifier(q,u)
        else:
            q.s=old
            q.pop('第 m 测点')
            i=q.number()
            demand(1<=i<=len(P));z=P[i-1]
            q.pop(COUNTERS+' 笔 号')
        group.append(z);demand(q.s!=old)
        if q.pop('至 到 ~'):
            last=refset_single(P,q)
            demand(len(group)==1 and z.i<=last.i)
            group=list(P[z.i-1:last.i]);break
        if q.pop('、 与 和 跟 以及 及'):
            if q.s.startswith(('上限','下限','中点')):raise Miss()
            continue
        if q.s.startswith(('第二','第三','第四','第五','第六','第七','第八')):continue
        if q.s[:1] in list('一二三四五六七八') and q.s[1:2] in list('号件点笔处'):continue
        break
    demand(group and len(set(group))==len(group))
    q.pop('这两处 这两件 这两个 这两点 两处 两件 两点'.strip() if len(group)==2 else '这批点位')
    return tuple(group),q.s

def refset_single(P,q):
    s=q.s
    x=q.pop(OPEN_END+' '+CLOSE_END)
    if x:
        demand(not (x=='第一' and q.s.startswith(('十','百'))))
        p=P[0] if x in OPEN_END.split() else P[-1]
    else:
        q.pop('第 m 测点');i=q.number();demand(1<=i<=len(P));p=P[i-1]
    qualifier(q,x)
    demand(q.s!=s);return p

def span1(q):
    # Atomic physical quantity with unit; return value in micrometres.
    m=re.match(r'(?:[0-9]+(?:\.[0-9]+)?|[零一二三四五六七八九十百两]+)(?:毫米|微米|丝|mm|μm|um)',q.s)
    demand(m)
    v=amount(m[0]);demand(v is not None)
    q.s=q.s[len(m[0]):]
    return Fraction(v)

def move(P,cs):
    q=Input(cs[0])
    if q.pop('从 由 自'):
        p=refset_single(P,q)
        q.pop('爬 跳 走 移 变化')
        q.must('到 至')
        end=refset_single(P,q)
        if not q.s:
            demand(len(cs)==2);q=Input(cs[1])
        else:demand(len(cs)==1)
        op=q.must(UP+' '+DOWN+' 上升 下降 增 减 增加 减少 上涨 降低 升 降')
        v=1 if op in (UP+' 上升 增 增加 上涨 升').split() else -1
        d=(end.x-p.x)*v
        return arith((p,end),'后一读数减前一读数' if v>0 else '前一读数减后一读数',d,q,directed=True)
    p=refset_single(P,q)
    q.pop('若 假如 要 想要')
    if q.pop('追上 达到 赶上 变成 补到'):
        end=refset_single(P,q);q.end();demand(len(cs)==2)
        q=Input(cs[1]);q.pop('还得 需要 需 得 还需 要 再 须 应当 应 必须')
        q.must('往 朝 向')
        way=q.must(TOWARD+' '+AWAY)
        q.pop('走 调 调整 挪 移')
        v=1 if way in TOWARD.split() else -1
        return arith((p,end),'目标读数减当前读数' if v>0 else '当前读数减目标读数',v*(end.x-p.x),q,directed=True)
    q.pop('还 可以 还能 还可以')
    q.must('往 向 朝')
    v=1 if q.must(TOWARD+' '+AWAY) in TOWARD.split() else -1
    q.pop('挪 动 平移 移 移动 调 调整 走 让')
    delta=span1(q)
    q.pop('才 就 则 后')
    q.pop('刚好 恰好 正好 也')
    q.pop('进了 刚进 落入 回到 进入 是 属于')
    tag=q.must(CLASS_IN+' '+CLASS_OUT+' '+CLASS_EDGE+' 碰边')
    q.end()
    value=p.x+v*delta
    pred='边' if value in (p.low,p.high) else '内' if p.low<value<p.high else '外'
    expected='内' if tag in CLASS_IN.split() else '外' if tag in CLASS_OUT.split() else '边'
    ok=expected==pred
    selected=(p,)
    why=f'{p.key} {p.x} {"+" if v>0 else "−"} {fmt(delta)} = {fmt(value)} μm，移动后为'+dict(内='严格限内',边='触限',外='越限')[pred]
    if len(cs)==2:
        demand(expected=='边')
        q=Input(cs[1]);other=refset_single(P,q)
        q.must('往 朝 向')
        d=1 if q.must(TOWARD+' '+AWAY) in TOWARD.split() else -1
        q.pop('也 只有 也是 还可以')
        if q.pop('一样 相同 同样'):v2=delta
        else:v2=span1(q)
        q.end()
        target=other.high if d>0 else other.low
        ok=ok and other.low<other.x<other.high and (target-other.x)*d==v2
        why+=f'，{other.key}沿指定方向至边界为 {fmt((target-other.x)*d)} μm'
        selected+=(other,)
    else:demand(len(cs)==1)
    return Check(ok,why,selected)

def combined_deviation(P,cs):
    q=Input(cs[0]);a=refset_single(P,q)
    q.must('差 低于 低过 不到 低过 欠')
    q.must(LOWER);q.must('和 加上 与 以及 及')
    b=refset_single(P,q)
    q.must('超 超过 高于 高出 越过');q.must(UPPER)
    if q.s:demand(len(cs)==1)
    else:demand(len(cs)==2);q=Input(cs[1])
    q.pop('两处 两者')
    q.pop('越限量 缺口 差额 偏差 绝对值 超差量')
    q.must('合起来 合计 之和 共 总共 加起来 加一起 共计')
    x,y=a.low-a.x,b.x-b.high
    c=arith((a,b),f'两处越限量之和 {x} + {y}',x+y,q)
    return Check(x>0 and y>0 and c.ok,c.why,(a,b))

def aggregates(P,cs):
    from decimal import Decimal
    q=Input(cs[0])
    if not q.pop('全组 全部 整组'):
        demand(q.number()==len(P));q.must(COUNTERS+' 笔')
    q.pop(OBS+' 数值');q.pop('的')
    types='中位数 均值 平均数 平均值'
    a=q.must(types);q.must('与 跟 和 同');b=q.must(types)
    q.must('一样 一致 相同 相等 等值');q.end()
    demand(len(cs)==2 and '中位数' in (a,b))
    q=Input(cs[1]);q.must('均为 都为 都是 同为')
    if re.fullmatch(r'\d{1,5}\.\d{3}',q.s):q.s+='毫米'
    v=span1(q);q.end()
    vals=sorted(p.x for p in P)
    med=Fraction(vals[len(P)//2]+vals[(len(P)-1)//2],2)
    mean=Fraction(sum(vals),len(P))
    return Check(mean==med==v,'均值 '+fmt(mean)+' μm，中位数 '+fmt(med)+' μm',P)

def sides(P,cs):
    demand(len(cs)==2)
    q=Input(cs[0]);g,_=refset(P,q);demand(len(g)==2)
    a,b=g
    q.pop('均 都 一起')
    if q.pop('在带外 超差 越限 在公差带外 在外面'):
        q.end();q=Input(cs[1])
        q.pop('但 而且 且 不过')
        q.pop('方向 偏向 越限方向')
        q.pop('刚好 正好 恰好')
        w=q.must('相反 同一边 相同 同侧 不同 相向')
        q.end()
        x=a.x<a.low;y=b.x<b.low
        return Check(state(a)==state(b)=='外' and (x!=y)==(w in ('相反','不同','相向')),
                     a.key+' '+a.verdict+'，'+b.key+' '+b.verdict,g)
    u=q.must('分居 位于 在 处于')
    q.must(REF);q.pop('的')
    where=q.must('两侧 两边 同侧 同一侧 同一边')
    q.end();q=Input(cs[1])
    q.must('偏差绝对值 偏离量 距离 偏离距离 距中心的距离')
    value=q.must('相等 相同 一样 不同 不等')
    q.end()
    x=a.x-axis(a,'中心');y=b.x-axis(b,'中心')
    direct=x*y<0 if where in ('两侧','两边') else x*y>0
    return Check(direct and (abs(x)==abs(y))==(value not in ('不同','不等')),
                 f'{a.key} 与 {b.key} 相对各自中心的有符号偏移为 {fmt(x)}、{fmt(y)} μm',g)

def status(P,cs):
    done=[]
    for s in cs:
        q=Input(s)
        if q.pop('首尾 头尾 两头'):
            g=(P[0],P[-1]);q.pop('正好 刚好 恰好')
            q.must('卡在 贴着 压在');q.must('两头 两端 上下限')
            ok={p.x for p in g}=={P[0].low,P[0].high} and P[0].low==P[-1].low and P[0].high==P[-1].high
            done.append(Check(ok,'，'.join(p.key+p.verdict for p in g),g))
        elif done and q.pop('相距 间距 相差'):
            g=done[-1].points;demand(len(g)==2)
            done.append(arith(g,'读数差',abs(g[0].x-g[1].x),q))
        else:
            p=refset_single(P,q)
            q.pop('正好 恰好 刚 刚好 正 仅 只是')
            q.pop('在 处于 到 到达 抵达 贴着 压到 贴在 刚到')
            ref=q.must(UPPER+' '+LOWER+' '+REF)
            ok=Fraction(p.x)==axis(p,'上限' if ref in UPPER.split() else '下限' if ref in LOWER.split() else '中心')
            done.append(Check(ok,p.key+' '+p.verdict+'，中心 '+fmt(axis(p,'中心'))+' μm',(p,)))
        q.end()
    return Check(all(z.ok for z in done),'；'.join(z.why for z in done),tuple(dict.fromkeys(p for z in done for p in z.points)))

def exemption(P,cs):
    allowed=[];omitted=[];exclusive=False;act=False;hold=False
    for text in cs:
        q=Input(text)
        if text.startswith(('别的','其他','其余','剩下')):
            q.must('别的 其余 其他 剩下');q.pop('一个 一件 一处 一项');q.pop('都 均')
            q.must('别漏 不许漏 不能漏 要复量 全复检 复验 都检')
            q.end();demand(omitted)
            allowed.extend(p for p in P if p not in omitted);continue
        q.pop('先 请 目前')
        if q.pop('别流转 不转序 暂扣 先隔离 隔离 留置 等复验'):
            q.end();hold=True;continue
        if q.pop('在隔离区 放隔离区 进隔离区'):
            q.pop('等 待 等待');q.must(RETEST);q.end();hold=True;continue
        if q.pop('只 仅 只要 只需 仅需'):exclusive=True
        g,_=refset(P,q)
        q.pop('都 一概 均 可')
        if q.pop('不用 不需要 无需 免于 不必 不 免去 免'):
            demand(q.pop(RETEST+' 再量 测 重量 量 了') or act)
            omitted.extend(g)
        else:
            q.pop('需要 要 得 应 必须')
            q.must(RETEST+' 再量 重新量 补量')
            allowed.extend(g);act=True
        q.pop('了');q.end()
    demand(hold and (allowed or omitted))
    missing=tuple(p for p in P if state(p)!='内' and p not in allowed)
    if any(p in omitted and state(p)!='内' for p in P) or (exclusive and missing):
        return Check(False,'复测计划漏掉 '+ids(tuple(p for p in P if state(p)!='内' and (p in omitted or p in missing))),missing)
    demand(not missing and not set(allowed)&set(omitted))
    return Check(True,'必测项均已列入复测计划：'+(ids(tuple(allowed)) or '无'),tuple(allowed))

KIND = {
    "外": (CLASS_OUT+" 落在外面 出去 跑出了公差带",lambda p:state(p)=="外"),
    "触限": (CLASS_EDGE+" 压着线 贴线",lambda p:state(p)=="边"),
    "严格限内": (CLASS_IN,lambda p:state(p)=="内"),
    "偏小": ("低于下限 下限以下 低过下限 不足下限 低于下界",lambda p:p.x<p.low),
    "偏大": ("高于上限 上限以上 高过上限 超过上限 高于上界",lambda p:p.x>p.high)
}
def category(q):
    name=q.must(' '.join(w for w,f in KIND.values()))
    return next((kind,fn) for kind,(w,fn) in KIND.items() if name in w.split())

def scoped_count(P,cs):
    """Two complete clauses bind a subset and cardinality. Omitted rows
    are identified by a predicate, never by a substring in the count."""
    demand(len(cs)==2)
    first=Input(cs[0]);second=Input(cs[1])
    group=P;valid=True;why=[]
    unit=COUNTERS+' 笔 个数值'
    if first.pop('刨去 剔除 不算 略去 排除 去掉 除去 扣掉 扣除'):
        both=first.pop('上下两头 上下两端 两头 两端 上下限')
        excluded_n=None
        if first.s[:1] in tuple('一二两三四五六七八0123456789'):
            excluded_n=first.number();first.must(unit)
        first.pop('正好 刚好 恰好 刚巧')
        kind,test=category(first)
        first.pop('的 的点 那些点 的读数 的数值')
        excluded=tuple(p for p in P if test(p));demand(excluded)
        if both:
            demand(kind=='触限')
            valid=any(p.x==p.high for p in excluded) and any(p.x==p.low for p in excluded)
        if excluded_n is not None:valid=valid and len(excluded)==excluded_n
        group=tuple(p for p in P if not test(p))
        why.append('剔除'+ids(excluded))
        second.must('其他 余下 另外 其余 剩余 剩下 余下的')
        if second.s[:1] in tuple('一二两三四五六七八0123456789'):
            n=second.number();second.must(unit)
            valid=valid and n==len(group)
            why.append(f'余下 {len(group)} 项')
        second.pop('内 里 中 当中 里面')
    elif first.s.startswith(('头','前','后','尾','最后','最前')):
        side=first.must('头 前 后 尾 最后 最前')
        n=first.number();first.must(unit)
        first.pop('内 里 中 当中 里面')
        demand(1<=n<=len(P))
        group=P[:n] if side in ('头','前','最前') else P[-n:]
    else:
        row=refset_single(P,first)
        first.pop('那处 这处 这一处 那一处 这里 那里 这个 那个')
        first.pop('也 只 只能 就')
        first.must('算 属于 算是 按 计为 属 记作 判为 算作')
        kind,check=category(first)
        valid=check(row)
        why.append(row.key+' 实际'+row.verdict+'，声称'+kind)
    first.end();demand(group)
    q=second
    q.pop('因而 所以 可见 于是 这样 总计 也就是 也就是说')
    if any(q.s.startswith(w) for words,_ in KIND.values() for w in words.split()):
        kind,test=category(q)
        q.pop('的点 的数值 的读数 的')
        q.pop('一共 共 合计 总共 总计')
        comp,w=q.relation();expected=q.number();q.must(unit)
    else:
        q.pop('恰有 正好有 刚好有 共有 总共有 其中有')
        if q.pop('都 全都 均 全部'):
            comp,w=q.relation();expected=len(group)
        else:
            comp,w=q.relation();expected=q.number();q.must(unit)
            q.pop('抄的 记录的 登记的 抄写的 读数 实测值 数值')
            if q.pop('都 全部 均 全都'):valid=valid and len(group)==expected
            q.pop('为 是 属于')
        kind,test=category(q)
    q.end()
    matched=[p for p in group if test(p)]
    why.append(f'{ids(group)} 中，{kind} {len(matched)} 项，原句要求{w}{expected}项')
    return Check(valid and comp(len(matched),expected),'；'.join(why),tuple(P))

def edge_direction(P,cs):
    """Directional bound with explicit equality or exclusion of equality."""
    demand(len(cs)==2)
    q=Input(cs[0]);p=refset_single(P,q)
    near=q.pop('差一点 差点 差一些 还差一点 还差点')
    if near:
        q.pop('才 就 能 才能');q.must('碰到 到 摸到 到达 挨到')
    else:
        q.pop('还');q.must('未 没 没有 不曾 尚未')
        direction=q.must('冲过 越过 超过 超出 跌破 低过 跌过')
    ref=q.must(UPPER+' '+LOWER);q.end()
    high=ref in UPPER.split()
    dist=p.high-p.x if high else p.x-p.low
    q=Input(cs[1]);q.pop('还 只是 不过 而是 就是 仅仅')
    if near:
        q.must('没 未 没有 尚未')
        q.must('碰到 挨着 到 够到 触及 贴上 摸到')
        ok=dist>0
    else:
        demand(high==(direction not in ('跌破','低过','跌过')))
        q.pop('正好 刚好 恰好 刚')
        q.must(CLASS_EDGE+' 贴上线 挨着 碰上 相等 贴上 贴住 等于它')
        ok=dist==0
    q.end()
    return Check(ok,f'{p.key} 至{"上" if high else "下"}限方向余量 {dist} μm，复核'+('未达边界（不评价远近）' if near else '触限'),(p,))

def compile_all(P,draft):
    if not 1<=len(P)<=8:return {}
    out={}
    for n,fns in ((2,(move,combined_deviation,aggregates,sides,status,scoped_count,edge_direction)),(3,(exemption,))):
        proof=attempt(P,parts(draft[n-1]),fns)
        if proof:out[n]=proof
    return out
