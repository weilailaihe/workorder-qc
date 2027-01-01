"""Typed containment scope. Measure annotations never serve as evidence of
a completed retest. Unrecognized tails and implicit omissions remain open.
"""
from equations16 import Input,Miss,demand,Check
from binding16 import naming,numeric,relation
from language12 import clean
import re

QUAL='触限 压线 触边 越限 超差 越界 触上限 触下限 越上限 越下限 限内 严格限内'
ACT='隔离 隔离存放 暂扣 单独隔离 分开存放 单独存放 封存 暂存'
TEST='复测 复检 复验 重测 复量'
OBLIG='须 需 要 应 应当 务必 需要 必须 请 先 计划 拟 拟先 建议 要求 将'
ALL='均 都 均需 全部 一并 逐一 逐点 分别 一律'
NIL='暂未 尚未 未 还没 还未 没有 尚无'
def fits(p,kind):
    if kind in ('触限','压线','触边'):return p.x in (p.high,p.low)
    if kind in ('越限','超差','越界'):return p.x<p.low or p.x>p.high
    if kind in ('限内','严格限内'):return p.low<p.x<p.high
    return kind==p.state

def annotation(t,point):
    ok=True
    for part in t.split(','):
        q=Input(part)
        q.pop('实测值 实测 读数')
        if q.s[:1].isdigit():
            x=numeric(q,True)
            ok=ok and x==point.x
            if not q.s:continue
        if q.s in QUAL.split():
            ok=ok and fits(point,q.s);continue
        if q.s.startswith(('低','高')) and q.s[1:2].isdigit():
            sign=-1 if q.s[0]=='低' else 1
            q.s=q.s[1:];amount=numeric(q)
            ok=ok and amount>0 and point.x==(point.low-amount if sign<0 else point.high+amount)
        else:
            status,why=relation(q,point)
            ok=ok and status
        q.end()
    return ok

def arguments(q,pts):
    members=[];errors=[];pred=''
    while True:
        next_kind=q.pop(QUAL)
        if next_kind:
            q.pop('的 点 的点');pred=next_kind
        p=naming(q,pts)
        demand(p and p not in members)
        added=[p]
        if q.pop('到 至 ~ - —'):
            last=naming(q,pts)
            demand(last and p.i<last.i)
            added=pts[p.i-1:last.i]
        for item in added:
            demand(item not in members)
            if pred and not fits(item,pred):errors.append(item)
            members.append(item)
        if q.pop('('):
            demand(len(added)==1 and ')' in q.s)
            body,q.s=q.s.split(')',1)
            demand(body and '('not in body)
            if not annotation(body,p):errors.append(p)
        join=q.pop('、 和 与 及 以及 ,以及 ,和 ,与')
        if not join:break
        if ','in join:pred=''
    if q.pop('按 作为'):
        kind=q.must(QUAL);q.must('处理 对待')
        errors.extend(t for t in members if not fits(t,kind))
    return members,errors

def program(q):
    q.pop(',');q.pop(OBLIG);q.pop(ALL);q.pop(OBLIG)
    q.pop('立即 优先 先 暂时')
    q.must(ACT)
    q.pop('后 再 并 , 及 同时 然后 ,再 ,并')
    q.pop('先 随后 申请 安排 待 等 等待 并需 要求 再 交 交给 请')
    q.pop('计量室 品质部 质检员 计量员 检验员 品质 质检')
    q.pop('安排 进行 重新 逐项 分别 逐点 逐个 逐件 单独')
    q.must(TEST);q.pop('确认');q.end()

def verify(pts,text):
    raw=clean(text).strip('。')
    demand(raw and len(raw)<=350)
    # Never split a decimal or a comma inside a point annotation.
    units=re.split(r'[;。\n]|,(?![^()]*\))(?=尚未|暂未|未实施|未执行|未开始|还没|其余|剩余|未复测|复测前)',raw)
    demand(1<=len(units)<=4)
    q=Input(units[0]);q.pop(OBLIG);q.pop('对 将 把 请将 先将')
    primary,errors=arguments(q,pts)
    program(q)
    omitted=[];others=[p for p in pts if p not in primary]
    for t in units[1:]:
        q=Input(t)
        if q.pop('复测前 未复测 复验前 复检前 未复检'):
            q.must('不得 不能 不 禁止 不予 暂不');q.must('转序 放行 关单 出货 发运 移交');q.end();continue
        if q.pop(NIL):
            q.must('执行 开展 实施 开始 完成 进行');q.pop(ACT+' '+TEST);q.end();continue
        if q.pop('其余 剩余 其他'):
            q.pop('各');q.pop('点 测点 各点 点位 测量点')
            q.must('记录 正常记录 登记 记录留存 留存记录 留存 记录在案')
            q.end();continue
        rest,extra=arguments(q,pts);errors.extend(extra)
        demand(all(x in others for x in rest))
        if q.pop('也 同样 还 另外 另 仍然 也应 也要'):
            program(q)
            primary=list(primary)+list(rest)
            others=[p for p in pts if p not in primary]
            continue
        if q.pop('不 暂不 不用 无需 不必 免予'):
            q.must(ACT+' '+TEST);q.end()
            omitted.extend(p for p in rest if not p.low<p.x<p.high)
        else:
            kind=q.must(QUAL)
            errors.extend(p for p in rest if not fits(p,kind))
            if q.pop(','):q.must('登记 正常记录 记录 记录留存')
            q.end()
    gap=[p for p in others if not p.low<p.x<p.high]
    if errors or omitted:
        fault=tuple(dict.fromkeys(errors+omitted))
        return Check(False,'核对原表及隔离范围。'+'、'.join(p.key+' '+p.state for p in fault)+'，与处置描述不符。',fault)
    # Missing points alone do not establish an exemption.
    demand(not gap)
    return Check(True,'计划隔离并复测 '+'、'.join(p.key for p in primary)+'，范围覆盖所有触限、越限点。尚未证明已经执行。',tuple(primary))

def assess(pts,text):
    try:return verify(pts,text)
    except Miss:return
