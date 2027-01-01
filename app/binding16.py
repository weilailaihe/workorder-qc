"""Compound inspection facts, with point references or uniquely matched readings.

A dimension name is not itself a reference. If the row carrying a reading is
ambiguous, no claim is certified. A local decimal is never rounded to fit.
"""
from decimal import Decimal
from dataclasses import dataclass
from equations16 import Input,Miss,demand,Check
from language12 import clean,count
import re

UNIT={'mm':1000,'毫米':1000,'μm':1,'um':1,'微米':1,'cm':10000,'厘米':10000}
FAMILY='总长 长度 全长 高度 厚度 厚 板厚 折边高 折边宽 折边长 宽度 宽 总宽 外径 内径 孔距 中心距 孔径 直径 半径 深度 槽宽 槽深 壁厚 间隔 间距 高 低 面差 平面度 高差 长 端距 距离'
DATA='读数 记录值 测值 测量值 数值 实际值 尺寸 实测值 实测 量得 结果 表上 实际'
EDGE='上界 上限 下限 下界'
MIN='低于 低出 小于 低过 低 低了 欠'
MAX='超 超上 超出 高于 超过 多出 大于 高出 超了'
EQ='触 等于 为 处在 恰等于 恰等 正好等于 刚好等于 正好在 刚好在 恰在 位于 达到'
DENY='并未 没有 未 没 并没有 不'
INSIDE='严格限内 严格在限内 严格处于限内 严格落在限内 限内 带内 合格 范围内 严格合格 在限内 在范围内 在公差带内'
EDGECASE='触限 压线 卡线 在界上 触边 压边 恰好触限'
OUTSIDE='越限 超差 超标 超限 处于限外 限外 越界 超出范围'
FIRST='确认 首件 首检 数据 量测 尺寸 测量 读数 记录 本件 实测 检验 原表 单件 结果 复算 数值'
SKIP='较 更 复测 复验 补测 返工 若 如果 只要 假定 可能 也许 曾经 将要 拟 之后 以前 预计 之前 设想 改成 应为 问号 ? “ ” 「 示例 举例 试算 约 近似 据说 原先 之前 曾 引用 看作 概数 反例 误写 错写 不是 并非 可能 疑似 待核 声称 说明 不确定 计划'
CARD='一二两三四五六七八九'
def numeric(q,positive=False):
    m=re.match(r'[0-9]{1,8}(?:\.[0-9]{1,6})?',q.s);demand(m)
    q.s=q.s[m.end():]
    unit=q.pop(' '.join(UNIT))
    demand(unit or '.' in m[0])
    n=Decimal(m[0])*UNIT.get(unit,1000)
    demand(int(n)==n and (n>0 if positive else n>=0))
    return int(n)

def boundary(q):
    word=q.must(EDGE)
    return 'high' if word[0]=='上' else 'low'

def relation(q,p):
    q.pop('为 判为 属于 属 判定为 实为 是 结果为 判定')
    deny=q.pop(DENY)
    if not deny:
        for vocab,test in ((INSIDE,p.low<p.x<p.high),(EDGECASE,p.x in (p.low,p.high)),(OUTSIDE,p.x<p.low or p.x>p.high)):
            phrase=q.pop(vocab)
            if phrase:return test,f'{p.key} {p.state}'
    if q.pop('与 和 跟'):
        key=boundary(q)
        if q.s and q.s[0].isdigit():demand(numeric(q,True)==getattr(p,key))
        q.must('一致 齐平 持平 相同 相等 等值')
        return (p.x==getattr(p,key))!=bool(deny),f'{p.key} {p.state}'
    op=q.must(MIN+' '+MAX+' '+EQ+' 距 离 差')
    if op=='超上':q.s='上'+q.s
    key=boundary(q);limit=getattr(p,key)
    sign=p.x-limit
    name='上限' if key=='high' else '下限'
    desc=f'{p.key} 实测 {p.x} − {name} {limit} = {sign} μm'
    if op in EQ.split():
        if q.s and q.s[0].isdigit():demand(numeric(q,True)==limit)
        return (sign==0)!=bool(deny),desc
    amount=abs(sign) if op in ('距','离','差') else -sign if op in MIN.split() else sign
    if op in ('超','超出','超过','超上') and key=='low':raise Miss
    if not q.s:return (amount>0)!=bool(deny),desc
    q.pop('了 有 为 是 相差 差 还有')
    delta=numeric(q)
    if delta==limit:
        demand(op not in ('距','离','差'))
        return (amount>0)!=bool(deny),desc
    demand(not deny)
    return (amount==delta and (amount>0 or op in ('距','离','差'))),desc

def dimension(q):
    m=re.match(r'[\u4e00-\u9fff]{1,12}',q.s)
    if not m:return False
    t=m[0]
    if any(w in t for w in NEG_TITLE.split()):return False
    if t.endswith(tuple(FAMILY.split())) and not any(w in t for w in '低于 高于 超过 等于 余量 超出 应 在 比 限 误差 相差 差值 偏移 原值 设计 标称 不 低'.split()):
        q.s=q.s[m.end():];return True
    return False

def naming(q,pts):
    m=re.match(r'(?:m0*([1-9]\d?)|第([1-9]\d?|[一二两三四五六七八])(?:点|处|项|个|行))',q.s)
    if not m:return
    idx=count(m[1]or m[2]);demand(1<=idx<=len(pts))
    q.s=q.s[m.end():]
    return pts[idx-1]

def quantify(q,n):
    m=re.match(r'([0-9]{1,2}|['+CARD+r'])(?:处|项|点|行|个点|个读数|个测点|个数)',q.s)
    if m:
        demand(count(m[1])==n)
        q.s=q.s[m.end():];return True
    return False

# A standalone descriptor is neither a reading nor a process event.
SUFFIX='件 轴 瓦 套 盘 盖 块 沟槽 缸 棒 梁 孔 边 杆 环 管 轮 槽 齿 板 座 体 台 架 筒 机 壳 面 圈 片 头 箱 销 梯 肋 底座 端面 轴颈 螺纹 支撑 夹具 零件 工件 试样 样品 首检 首件 测量 读数 实测 原表 尺寸 测点 读值 原始值 数据 序号 测量结果'
NEG_TITLE='不 无 否 隔离 返工 反例 未 合格 转序 签 检定 已 作废 闭环 收到 确认 认定 超 重测 维修 整改 审批 复核 同意 完成 换过 允许 通过 禁止 执行 转运 退货 提交 入库 放 出货 生产过 检出 正常 异常 故障 缺 少 多于 之前 结案 全部 每个 上次 所有 假设 区间 拒绝 示范 需要 应该 暂停 仅限 原因 失效 破损 变形 松动 失准 报废'
def title(t):
    return (bool(re.fullmatch('[\u4e00-\u9fff]{1,14}',t))
            and t.endswith(tuple((SUFFIX+' '+FAMILY).split()))
            and not any(x in t for x in NEG_TITLE.split()))

def header(q,pts):
    if ':' not in q.s:return
    head,q.s=q.s.split(':',1)
    demand(bool(q.s))
    a=Input(head);demand(len(head)<=32 and not any(z in head for z in NEG_TITLE.split()))
    # Headers must be neutral titles. Never discard a count or a specification.
    demand(not any(x in a.s for x in '仅 均 都 全部 合格 达标 以下 限内 确认 超 标准 没有 无 触限 越 低于 高于 不 不是 已 只 至少 至多 最少 最多 其中 除'.split()))
    m=re.match('[\u4e00-\u9fff]{0,15}?(?=['+CARD+'0-9]|$)',a.s)
    if m:
        demand(not any(z in m[0] for z in '大小多少大于小于'))
        a.s=a.s[m.end():]
    quantify(a,len(pts))
    if a.s:
        a.pop(FAMILY)
        if a.s:
            lo=numeric(a,True);a.must('~ 至 到 - —');hi=numeric(a,True)
            demand(all((p.low,p.high)==(lo,hi)for p in pts))
    a.end()

def summary_check(q,pts,subjects,all_referred):
    m=q.s
    q.pop('以上 上述 前述 这些 这 这几处')
    quant=quantify(q,len(subjects))
    marker=q.pop('均 都 全部 皆 均为 全都')
    if not (marker or quant):
        q.s=m;return
    demand(subjects and all_referred)
    q.pop('属 属于 处于 是')
    if q.s.startswith(('在','落在','位于')) and re.search(r'\d',q.s):
        q.must('在 落在 位于')
        low=numeric(q,True);q.must('与 和 至 ~ 到 -');high=numeric(q,True)
        q.must('之间 以内 范围内 内')
        demand(low<high)
        result=[(low<=p.x<=high,f'{p.key} 数值 {p.x} 与闭区间 {low} 至 {high} μm') for p in subjects]
        q.end()
        return result
    text=q.s;result=[]
    for p in subjects:
        v=Input(text);result.append(relation(v,p));v.end()
    q.s=''
    return result

def listing(pts,text):
    s=clean(text)
    demand(bool(s) and not any(k in s for k in SKIP.split()))
    demand('m0' in s or '第' in s or any(k in s for k in FAMILY.split()))
    q=Input(s);header(q,pts)
    # Semicolons end the current point group. A following explicit count
    # may reopen the last N unique rows, never an arbitrary earlier group.
    groups=[[x for x in re.split('[,、]',t) if x] for t in re.split(r'[;。\n]',q.s) if t]
    notes=[];referred=[];recent=[]
    for j,statements in enumerate(groups):
        if not j and len(statements)>=2 and title(statements[0]) and statements[1].startswith(('m0','第')):
            statements=statements[1:]
        active=[];bare=[];last=None;closed=False
        for frag in statements:
            q=Input(frag)
            subjects=list(active)
            if not subjects and recent:
                probe=Input(frag)
                probe.pop('以上 上述 前述 这些 这 这几处')
                if probe.s[:1] in tuple('0123456789'+CARD):
                    size=probe.number()
                    if size==len(recent):subjects=list(recent)
            whole=summary_check(q,pts,subjects,bool(subjects))
            if whole:
                notes.extend(whole);bare=[];closed=True;continue
            explicit=naming(q,pts)
            if explicit is None and 'm0' in q.s:
                demand(q.s.index('m0')<=9 and dimension(q));explicit=naming(q,pts)
            dim=dimension(q)
            q.pop(DATA);q.pop('= 为 是 :')
            read=bool(q.s and q.s[0].isdigit())
            if read:
                demand(not bare)
                val=numeric(q,True)
                if explicit is None:
                    demand(dim)
                    matches=[p for p in pts if p.x==val];demand(len(matches)==1)
                    explicit=matches[0]
                notes.append((val==explicit.x,f'{explicit.key} 原表实测 {explicit.x} μm'))
            if explicit:
                if closed:active=[];closed=False
                last=explicit
                if explicit not in referred:referred.append(explicit)
                if explicit not in active:active.append(explicit)
                if not read:bare.append(explicit)
            else:
                demand(not dim)
            demand(last is not None)
            if not q.s:
                demand(explicit);continue
            group=bool(q.pop('均 都 皆 全部'))
            targets=(active if group else bare) or [last]
            if len(targets)>1:demand(not read)
            for p in targets:
                test=Input(q.s);notes.append(relation(test,p));test.end()
            bare=[]
        demand(not bare)
        if active:recent=list(active)
    demand(notes and referred and len(referred)<=len(pts))
    # A bare reference without any value or predicate is not a proof.
    demand(all(any(p.key in note for _,note in notes)for p in referred))
    bad=[why for ok,why in notes if not ok]
    why='；'.join(dict.fromkeys(bad or [why for _,why in notes]))
    return Check(not bad,why,tuple(referred))

def inspect(pts,line):
    try:return listing(pts,line)
    except Miss:return None
