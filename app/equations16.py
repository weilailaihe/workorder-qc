"""Small compositional grammar for checkable shop-floor statements.

Every production consumes its entire span. References bind to *positions*
in the original table. No training set, item ID or external model required.
Only return an audit when all operands, scopes and units are determinate.
"""
from dataclasses import dataclass
from fractions import Fraction
from operator import eq, ge, gt, le, lt, ne
from scope15 import Check, parts, select, state, amount
from language12 import count
from review12 import RISK, OPEN, summarize
from certificates14 import proof
from functools import lru_cache

@lru_cache(256)
def vocab(items):
    return tuple(sorted(set(items.split()),key=len,reverse=True))

class Miss(Exception):
    pass

def demand(test):
    if not test:
        raise Miss()

@dataclass
class Input:
    s:str

    def pop(self, words):
        word=next((x for x in vocab(words) if self.s.startswith(x)),'')
        self.s=self.s[len(word):]
        return word

    def must(self,words):
        w=self.pop(words)
        demand(w)
        return w

    def end(self):
        demand(not self.s)

    def rows(self,points,n=0):
        self.pop('测点 点位 工件 样件')
        g,s=select(points,self.s)
        # Allow mixed references such as "M01、第四件和末件".
        # The old selector alone supports abbreviated ranges, so try it first.
        if not g or s.startswith(('、','和','与','及','跟')):
            import re
            chunks=re.split('[、和与及跟]',self.s)
            if len(chunks)>1:
                stack=[]
                for j,chunk in enumerate(chunks):
                    piece,left=select(points,chunk)
                    demand(piece and (not left or j==len(chunks)-1))
                    stack.extend(piece)
                g=tuple(stack);s=left
        demand(g and len(set(g))==len(g) and (not n or len(g)==n))
        self.s=s
        return tuple(g)

    def scalar(self):
        self.pop('了 为 是')
        v=amount(self.s)
        demand(v is not None)
        self.s=''
        return Fraction(v)

    def number(self):
        i=0
        while i<len(self.s) and self.s[i] in '0123456789一二两三四五六七八九十零':
            i+=1
        demand(i)
        k=count(self.s[:i])
        demand(k is not None)
        self.s=self.s[i:]
        return k

    def relation(self):
        k=self.pop('小于等于 大于等于 不低于 不小于 不少于 至少 不高于 不大于 不超过 至多 不到 不足 低于 小于 少于 大于 超过 多于 高于 不等于 等于 恰为 刚好 恰好 是 为 有')
        return next((fn for fn,a in OPS if k in a.split() and k),eq), k or '等于'

OPS=((le,'小于等于 不高于 至多 不大于 不超过'),(ge,'大于等于 至少 不低于 不小于 不少于'),
     (lt,'不到 不足 低于 小于 少于'),(gt,'超过 高于 多于 大于'),(ne,'不等于'))
UP='多 高 大 偏高 偏大 偏长 长 高出 多出 大出 大于 高于 多于'
DOWN='少 低 小 偏低 偏小 偏短 短 低了 少了 小于 低于 少于'
CMP=UP+' '+DOWN
AXES='上下限的中点 上下限中点 公差带的中心 公差带中心 公差带中点 上下限的中心 中心值 中心 中值 中点 上限 下限 上界 下界'
COUNTERS='个测点 个读数 个点 个数据 项 零件 件 行 个 点 处'
EVERY='全组 本组 这一组 整组 整表 全表 所有 全部'
WIDTH='公差带宽度 公差带宽 公差宽度 公差区间宽度'
SPAN='极差 最大差值 最大差 最大跨度 跨度 读数差 距离 差值 相差 间距 之差'
OBS='表上读数 原始读数 读数 实测值 实测 测量值 示值 实际值 实际读数'
EXCLUDE='剔除 去掉 拿掉 排除 去除 不算 除去'
EDGE='触线 触限 压线 碰线 卡线 贴线 贴边 碰到边界 等于边界 等于上下限'
OPENING='请 请先 建议 先 需要 拟 计划 应 应当 必须 请将 拟将 将 把'
RETEST='重测 重新测量 重新检验 复检 复测 复量 复验 重检 重新量 再量'
QUARANTINE='留置 隔离 暂扣 封存 扣留 暂留'
def sign(w):return 1 if w in UP.split() else -1
def ids(g):return '、'.join(p.key for p in g)
def fmt(v):return str(int(v)) if int(v)==v else str(round(float(v),4))
def axis(p,ref):
    if ref in ('上限','上界'):return Fraction(p.high)
    if ref in ('下限','下界'):return Fraction(p.low)
    return Fraction(p.high+p.low,2)
def dist(p,ref):return abs(axis(p,ref)-p.x)
def arith(g,desc,value,c,directed=False):
    fn,rel=c.relation()
    expected=c.scalar()
    c.end()
    demand(expected>=0)
    return Check((not directed or value>0) and fn(value,expected),f'{ids(g)} {desc} = {fmt(value)} μm，核对“{rel} {fmt(expected)} μm”',g)
def span_group(q):
    first=q.s
    q.pop('的 之间的 之间 两者的')
    if not q.pop(SPAN):
        q.s=first
        q.pop('各点 各项')
        q.pop(OBS)
        q.pop('的')
        q.must(SPAN)
def compute_span(P,cs):
    q=Input(cs[0]);g=P
    if q.pop(EXCLUDE):
        excluded=q.rows(P)
        g=tuple(p for p in P if p not in excluded)
        q.end();demand(len(cs)==2)
        q=Input(cs[1]);q.pop('剩下的 剩余的 余下的 余下 剩余 其余 其他')
    else:
        demand(len(cs)==1)
        if not q.pop(EVERY) and not q.s.startswith(('极差','最大差','跨度')):
            g=q.rows(P)
    demand(len(g)>=2)
    span_group(q)
    lo=min(p.x for p in g);hi=max(p.x for p in g)
    value=hi-lo;expr=f'跨度 {hi} − {lo}'
    directed=q.pop('相比 比 较')
    if directed:
        q.must(WIDTH)
        widths={p.high-p.low for p in g}
        demand(len(widths)==1)
        w=next(iter(widths))
        v=sign(q.must(CMP))
        value=(value-w)*v
        expr=(f'跨度 {hi-lo} − 带宽 {w}' if v>0 else f'带宽 {w} − 跨度 {hi-lo}')
    return arith(g,expr,value,q,directed=bool(directed))

def reference(P,cs):
    demand(len(cs)==1)
    q=Input(cs[0])
    q.pop('首检表的 首检的 各点的 各项的 各点 各项 全部 各测点的 各测点')
    q.pop(OBS+' 数据 数值 尺寸 量值 尺寸数据')
    q.pop('均 请 详 具体')
    q.must('见 参照 参考 参见 详见 见于 以')
    q.must('首件检验表 首检表 测量原表 原表 检测表 原始记录 原始表格 原始测量表')
    q.pop('为准');q.end()
    return Check(True,'仅指向原始记录，没有新增数值、状态或放行主张',())

def explicit(P,cs):
    demand(len(cs)==1)
    q=Input(cs[0]);p,=q.rows(P,1)
    q.pop('的');field=q.must(OBS+' 上限 下限')
    x=p.high if field=='上限' else p.low if field=='下限' else p.x
    return arith((p,),field,x,q)

def relational(P,cs):
    q=Input(cs[0]);position=0
    if q.pop('以 拿 将 把'):
        base,=q.rows(P,1)
        q.must('为基准 作基准 作为基准 为参照 作参照 作为参照 作对照 为起点')
        if not q.s:
            demand(len(cs)>=2)
            q=Input(cs[1]);position=1
        p,=q.rows(P,1)
    else:
        p,=q.rows(P,1)
        q.pop('的');q.pop(OBS)
        q.must('比 相比于 较')
        base,=q.rows(P,1)
    demand(p!=base)
    q.pop('的');q.pop(OBS)
    if q.pop('距离 离 距'):
        ref=q.must(AXES)
        t=q.must('更远 更近 更靠近 远 近')
        v=1 if t.endswith('远') else -1
        left,right=dist(p,ref),dist(base,ref)
        label=f'到{ref}的距离'
        if position+1<len(cs):
            q.end();position+=1;q=Input(cs[position])
            q.must('远 远出' if v==1 else '近 近了')
    else:
        v=sign(q.must(CMP))
        left,right=p.x,base.x
        label='实测值'
    demand(len(cs)==position+1)
    a,b=(left,right) if v>0 else (right,left)
    if not q.s:
        return Check(a>b,f'{p.key}、{base.key}的{label}分别为 {fmt(left)}、{fmt(right)} μm',(p,base))
    return arith((p,base),label+f'比较 {fmt(a)} − {fmt(b)}',a-b,q,directed=True)

def offset(P,cs):
    demand(1<=len(cs)<=2)
    q=Input(cs[0]);p,=q.rows(P,1)
    q.must('距 距离 离')
    ref=q.must(AXES)
    q.pop('的距离 还差 差 相隔 相距 偏离')
    d=Fraction(p.x)-axis(p,ref)
    v=arith((p,),f'{p.key}距{ref}',abs(d),q)
    if len(cs)==2:
        right=Input(cs[-1]);s=sign(right.must(CMP));right.end()
        return Check(v.ok and s*d>0,v.why+f'，读数减基准为 {fmt(d)} μm',(p,))
    return v

def nearest(P,cs):
    demand(len(cs)==2)
    q=Input(cs[0]);q.pop('在')
    group=q.rows(P);q.must('中间 中 当中 之间 之中');q.end()
    duty=Input(cs[1]);p,=duty.rows(P,1)
    demand(p in group and len(group)>=2)
    w=duty.must('更接近 更靠近 最接近 最靠近 更远离 最远离')
    demand(len(group)==2 or w.startswith('最'))
    a=duty.must(AXES);duty.end()
    distmap=[dist(x,a) for x in group]
    right=max(distmap) if '远' in w else min(distmap)
    return Check(dist(p,a)==right and (w.startswith('最') or distmap.count(right)==1),
                 f'{ids(group)}距{a}的绝对距离依次为 '+ '、'.join(fmt(v) for v in distmap)+' μm',group)

def extremes(P,cs):
    findings=[]
    for part in cs:
        q=Input(part)
        side=q.must('最小值 最大值 最低值 最高值')
        lo=side in ('最小值','最低值')
        v=(min if lo else max)(p.x for p in P)
        group=tuple(p for p in P if p.x==v)
        demand(len(group)==1)
        p,=group
        if q.pop('在 落在'):
            q.must('下限 下界' if lo else '上限 上界');q.must('外 之外')
        else:
            q.must('低于 小于 跌破 低过' if lo else '高于 大于 超出 超 超过')
            q.must('下限 下界' if lo else '上限 上界')
        diff=p.low-v if lo else v-p.high
        result=arith(group,side+'越限量',diff,q)
        findings.append(Check(result.ok and diff>0,result.why,group))
    return Check(all(x.ok for x in findings),'；'.join(x.why for x in findings),tuple(x.points[0] for x in findings))

def boundary_counts(P,cs):
    q=Input(cs[0]);start=0
    if len(cs)==3:
        total=q.number();q.must(COUNTERS)
        q.pop('读数 测点 尺寸');q.must('中 里 里面 当中');q.end()
        demand(total==len(P));start=1
    demand(len(cs)-start==2)
    q=Input(cs[start])
    q.pop('若 如果 如')
    incl=not q.pop('不计 不算 不包含 不含 剔除 去掉 排除 不计入')
    if incl:q.pop('把 含 包含 包括 将 连')
    q.pop('正好 刚好 恰好 恰')
    q.must(EDGE)
    q.pop('的 的点 的测点 的读数 点')
    if incl:q.must('也计入 也包括 计算在内 算在内 计算在内 也算在内 算上 在内 计入')
    q.end()
    q=Input(cs[-1]);q.pop('落在 位于 在 处在')
    q.must('公差带 公差区间 带 限 公差范围')
    q.must('里面 之内 内 里');q.pop('的读数 的点 的 有效点')
    q.pop('一共 总共 共 合计')
    fn,w=q.relation();k=q.number();q.pop(COUNTERS);q.end()
    actual=sum(state(p)=='内' or incl and state(p)=='边' for p in P)
    return Check(fn(actual,k),f'{"含" if incl else "不含"}触限点，共 {actual} 处落在指定范围，原句为{w}{k}处',P)

def attempt(P,cs,parsers):
    if not cs:return
    for fn in parsers:
        try:return fn(P,cs)
        except Miss:pass

def retest(P,cs):
    demand(1<=len(cs)<=3)
    q=Input(cs[0]);q.pop(OPENING);q.pop('再 先 立即 全部')
    q.must(QUARANTINE)
    k=0
    if not q.s:
        k=1;demand(len(cs)>=2);q=Input(cs[k])
    q.pop('后 随后 然后 并 再 之后')
    only=q.pop('只需 只 仅 仅需 仅对 仅将 只对')
    must={p for p in P if state(p)!='内'}
    g=()
    if q.pop('除 除了'):
        exempt=q.rows(P);q.must('外 以外 之外');q.pop('其余 其他 剩余')
        q.pop('全部 都要 都 均要 全 均');q.must(RETEST)
        g=tuple(p for p in P if p not in exempt);only=True
    elif q.pop(RETEST):
        g=q.rows(P)
    elif q.pop('越限件 超差件 越限点 超差点'):
        q.must(RETEST);g=tuple(p for p in P if state(p)=='外')
        if len(cs)>k+1:
            q.end();k+=1;q=Input(cs[k]);q.must(EDGE)
            q.pop('的 点');q.must('免测 不复测 免复检 不用测 无需复测');only=True
    else:
        if not q.pop('全部 所有 全组 整组 全数'):
            n=q.number();q.must(COUNTERS)
            demand(n==len(P))
        q.pop('逐件 逐点 逐项 全部 都需 均需 全 都');q.must(RETEST)
        g=P
    q.end();demand(len(cs)==k+1)
    gap=tuple(x for x in P if x in must and x not in g)
    demand(not gap or only)
    return Check(not gap,'复验范围 '+(ids(g) or '空')+'，'+('遗漏必测 '+ids(gap) if gap else '覆盖所有触限和越限点'),g)

def past_documents(P,cs):
    # Assertions of completed work and independently filed proof are
    # separate facts. Only handle a closed list of positive statements.
    docs='签到表 培训记录 点检记录 培训表 复测单 复检单 复验单 维修记录 验收单 检测单 审批单 交接单 记录'
    actions='班前培训 培训 教育 培训签到 复验 复测 返工 维修 复检 换刀 校准 点检'
    kinds=[]
    for t in cs:
        q=Input(t);subject=q.pop(docs+' '+actions)
        q.must('已 已经 均已 都已 现已')
        pred=q.must('完成 办完 存档 签发 归档 提交 上传 入档 填好 签字 备案 归档完毕')
        if not subject:subject=q.must(docs+' '+actions)
        q.pop('了');q.end()
        kinds.append(subject)
    return Check(False,'原表无法证明下列事件已执行，请补交独立记录：'+'、'.join(kinds))

MEASURES=(reference,explicit,compute_span,relational,offset,nearest,extremes,boundary_counts)

def compile_all(P,draft):
    if not 1<=len(P)<=8:return {}
    out={}
    for n,handlers in ((2,MEASURES),(3,(retest,))):
        s=draft[n-1]
        if not s or len(s)>350:continue
        c=attempt(P,parts(s),handlers)
        if c is not None:out[n]=c
    for n in (1,3,5,6,7,8):
        if n not in out:
            z=attempt(P,parts(draft[n-1]),(past_documents,))
            if z is not None:out[n]=z
    import binding16,relations16
    if 2 not in out:
        t=draft[1]
        if t:
            result=binding16.inspect(P,t) or attempt(P,parts(t),(relations16.hypothetical,relations16.extrema,relations16.paired_offset))
            if result:out[2]=result
    if 3 not in out:
        result=attempt(P,parts(draft[2]),(relations16.retest_exclusion,))
        if result:out[3]=result
    if 3 not in out:
        import contain16
        result=contain16.assess(P,draft[2])
        if result:out[3]=result
    from discourse16 import compile_all as extended
    for k,v in extended(P,draft).items():out.setdefault(k,v)
    import aspect16
    for n in (1,3,4,5,6,7,8):
        if n not in out:
            more=aspect16.evaluate(P,n,parts(draft[n-1]))
            if more:out[n]=more
    import provenance16
    for n in (1,3,4,5,6,7,8):
        if n not in out:
            meaning=provenance16.assess(draft[n-1])
            if meaning:out[n]=meaning
    import assertions16
    for n in (1,3,4,5,6,7,8):
        if n not in out:
            meaning=assertions16.judge(draft[n-1])
            if meaning:out[n]=meaning
    from modality16 import judge
    for n in (1,3,4,5,6,7,8):
        if n not in out:
            meaning=judge(draft[n-1])
            if meaning:out[n]=meaning
    from event16 import resolve
    for n in (4,5,6,7,8):
        if n not in out:
            result=resolve(draft[n-1],n)
            if result is not None:out[n]=result
    return out

def enroll(record,draft,mapping):
    if not mapping or record['v14']['status']=='unavailable':return record
    fs=[];info=dict(record['v14']);audits=[]
    for f in record['facts']:
        n=f['section']
        if n in mapping and f['verdict'] in (OPEN,RISK) and f.get('authority')!='direct':
            f=dict(f,verdict='语义已识别',field='原表复算',authority='equation',actual=mapping[n].why,prior=f)
        fs.append(f)
    for n,z in mapping.items():
        if not z.ok:
            fs.append(dict(proof(n,draft[n-1],'原表复算',z.why,z.points),authority='certificate'))
        audits.append(dict(section=n,rows=[p.i for p in z.points],text=draft[n-1],reason=z.why,
                           match=z.ok,complete=True,method='原表关系式'))
    info['signedChecks']=[a for a in info.get('signedChecks',[]) if a['section'] not in mapping]+audits
    answer=summarize(record,fs)
    from event16 import assist
    if answer.get('manual'):
        cues={n:assist(draft[n-1],n) for n in answer['manual']}
        info['suggestedOrder']=sorted(cues,key=lambda n:-(cues[n] if cues[n]!=None else .5))
    answer['v14']=info
    return answer
