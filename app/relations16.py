"""Composition of typed differences. The same claim object works for named
bounds, signed residuals, a hypothetical correction and comparative references."""
from dataclasses import dataclass
from equations16 import Input,Check,Miss,demand,UP,DOWN,COUNTERS
from binding16 import EDGE,numeric,boundary,relation
from discourse16 import refset_single,category
from language12 import clean
from decimal import Decimal

@dataclass(frozen=True)
class Residual:
    point:object
    edge:str
    sign:int
    @property
    def delta(self):return (self.point.x-getattr(self.point,self.edge))*self.sign
    def note(self):
        p=self.point;v=getattr(p,self.edge)
        lhs,rhs=(p.x,v) if self.sign>0 else (v,p.x)
        return f'{p.key} {lhs} − {rhs} = {self.delta} μm'

def residual(pts,q):
    p=refset_single(pts,q);q.pop('实测 数值 读数 测量值 的读数')
    direction=q.pop('高于 大于 超出 超过 低于 低过 低于了 小于 少于 距 离 超')
    key=boundary(q)
    if direction in ('距','离'):sign=1 if p.x>=getattr(p,key) else -1
    elif direction:sign=1 if direction in ('高于','大于','超出','超过','超') else -1
    else:sign=1 if q.must('低了 少了 高了 多了 高出 低') in ('低了','少了','低') else -1
    if direction=='超' and key=='low':raise Miss
    result=Residual(p,key,sign)
    q.pop('相差 还差 差 有 差了 为 是 的量 的数值 的距离')
    return result

def paired_offset(pts,parts):
    demand(len(parts) in (2,3))
    a,b=map(Input,parts[:2]);left=residual(pts,a)
    v=numeric(a);a.end()
    b.pop('相对 对照 对比 比较 再看 相比于 和 跟 与 而')
    right=residual(pts,b);demand(left.point!=right.point)
    ok=left.delta==v and right.delta>=0
    notes=[left.note(),right.note()]
    if b.s and b.s[0].isdigit():ok=(numeric(b)==right.delta) and ok
    elif len(parts)!=3:raise Miss
    b.pop('相比 比起来 比 相比较');b.end()
    if len(parts)==3:
        q=Input(parts[2])
        order=q.must('前者 后者 第一个 第二个 前一个 后一个')
        q.pop('比前者' if order in ('后者','第二个','后一个') else '比后者')
        q.pop('还 要')
        symbol=q.must(UP+' '+DOWN)
        q.pop('出 了')
        diff=numeric(q);q.end()
        d=left.delta-right.delta
        if order in ('后者','第二个','后一个'):d=-d
        if symbol in DOWN.split():d=-d
        ok=ok and diff>0 and diff==d
        notes.append(f'按语句指定方向相减得 {d} μm')
    return Check(ok,'；'.join(notes),(left.point,right.point))

def hypothetical(pts,parts):
    demand(len(parts)==2)
    a,b=map(Input,parts)
    r=residual(pts,a);distance=numeric(a);a.end()
    b.pop('假设 假如 如果 若 再')
    b.must('往 向 朝')
    positive=b.must('上 下 正 负 大 小') in ('上','正','大')
    b.pop('调高 调低 调整 移动 移 改 修 移动了 调 加 减 修正 平移 挪')
    delta=numeric(b)
    b.pop('后 以后 之后')
    b.pop('也 仍 将 才 就 能 只能 只会 恰好 会 还是 就能 则 必然');b.pop('正好 刚好 是 为 属于')
    p=r.point;value=p.x+delta*(1 if positive else -1)
    from dataclasses import replace
    demand(value>0)
    match,why=relation(b,replace(p,x=value));b.end()
    return Check(r.delta==distance and match,r.note()+'；按假设移动后为 '+str(value)+' μm，'+why+'。未经实际复测。',(p,))

def extrema(pts,parts):
    demand(len(parts)==2 and len({p.high-p.low for p in pts})==1)
    a,b=map(Input,parts)
    start=a.must('最大值 最大 最小值 最小 最高 最低 最大读数 最小读数')
    a.must('、 和 与 跟 同 到 至')
    a.must('最小读数 最小 最低 最小值' if '大'in start or '高'in start else '最大读数 最大 最高 最大值')
    a.pop('两个 两项 两处 两个点 这两项 两点')
    a.pop('读数 实测值 数值 的读数 的值 两个读数')
    a.must('相差 相距 差 相隔 差值 差了 之差 间距')
    amount=numeric(a);a.end()
    b.must('比 相比 相对 较');b.must('公差带 公差带宽 公差宽度 允许范围 公差')
    op=b.must('宽出 宽 多 多出 大 窄 短 少 小')
    b.pop('了 出');delta=numeric(b);b.end()
    span=max(p.x for p in pts)-min(p.x for p in pts);width=pts[0].high-pts[0].low
    diff=(span-width)*(-1 if op in ('少','窄','短','小') else 1)
    return Check(span==amount and delta>0 and diff==delta,
      f'极差 {span} μm，公差宽度 {width} μm，按指定方向相差 {diff} μm。',tuple(pts))

def retest_exclusion(pts,parts):
    from equations16 import RETEST
    demand(len(parts) in (2,3))
    q=Input(parts[0]);p=refset_single(pts,q)
    # Undoing coverage is unsafe on a boundary as well as beyond it.
    q.pop('实测值 读数 实际')
    q.pop('也 仅 刚刚 正好 刚好 恰好 只 只是 才 恰')
    word=q.must('压线 触限 到界 触边 贴边 压边 到上限 到下限 触上限 触下限 越界 越限 超差')
    q.end()
    required=not p.low<p.x<p.high
    state=(p.x<p.low or p.x>p.high) if word in ('越界','越限','超差') else p.x in (p.low,p.high)
    if word.endswith(('上限','下限')):state=(p.x==(p.high if '上' in word else p.low))
    if len(parts)==3:
        q=Input(parts[1]);ok,_=relation(q,p);q.end()
        state=state and ok
    q=Input(parts[-1])
    q.pop('所以 因此 那么 这样 但是 不过 但')
    if q.pop(RETEST):
        q.pop('的时候 时 中 时可 时就 时可以')
        q.pop('可 可直接 可将 应 可以 直接 建议 就')
        q.must('省略 跳过 略去 免除 豁免 免去 排除')
        q.must('它 此项 此点 这一处 这一点 这项 这点 该点 该项 这一项 该处 这处')
        skip=True
    else:
        q.pop('它 此项 此点 这一处 这一点 这项 这点 该点 该项 这一项 该处 这处')
        q.pop('仍然 依旧 仍 也 还是 还')
        skip=bool(q.pop('可以不 无需 不用 不必 不再 不需要 不得 无须 免于 可以免于 可免于'))
        if not skip:q.must('需要 须 要 必须 需 得 应 应该 应当')
        q.pop('隔离并 隔离 安排 重新 进行 再')
        q.must(RETEST)
    q.end()
    return Check(state and not (skip and required),p.key+' '+p.verdict+('，必须隔离复测' if required else '，请核对处置范围'),(p,))
