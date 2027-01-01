"""Clause-level assertions. First classify the speaker's commitment to an event.
Then check its temporal state. A closed denial never consumes a following claim.
No fallback based on a bare action substring and no learned confidence cutoff.
"""
from equations16 import Check,Input,demand,Miss
from language12 import clean
from modality16 import PARTY,PRED,ASSERT,DOCS,DENY
from event16 import NOW,SUBJECT,FUTURE,DATA,TRAIN,WORK,AFFIRM
import re

EVENT=PRED+' 完成 实施 执行 落地 生效 解决 做 交接 移交 发运 签到 签认 收到'
REPORT=ASSERT+' 提及 确证 证实 宣告 表明 写明 预设 提出 假定 假设'
NO=DENY+' 不 无法 没 没有 未 不曾 并非 尚未 未曾 不足以 不能够'
TIMES=NOW+' 昨日 昨天 早上 刚才 上午 刚刚 刚 昨晚 今早'
ATTACHED=DOCS+' 整改单 验收单 复查单 入库单 变更单 测试单 通知单 反馈单 验收报告 签名'
ROLE=PARTY+' 主管 现场人员 本人'
def context(q):
    q.pop(NOW+' '+SUBJECT+' 这一段 这段 此处 这里 文中')
    q.pop(NOW+' '+SUBJECT)
    q.pop('并 也 还 仍 目前')
    q.pop('尚 暂')

def action(q):
    q.pop(ROLE)
    q.pop('在现场 在工位 现场')
    q.pop(TIMES)
    q.pop(AFFIRM+' 实际')
    if q.s not in ('完成了','完成过'):
        q.pop('做完了 做完 实施了 做了 进行了 进行 完成了 完成过 办理了')
    q.must(EVENT)
    q.pop('过 过了 了 好了 完毕 完成 完成了 到位 办妥')
    q.end()

def statement(t):
    q=Input(t)
    context(q)
    q.pop(ROLE)
    neg=q.pop(NO)
    if neg:
        if q.pop('拿到 收到 取得 获取 见到 看到 提供'):
            q.pop('了 对应的 相关的 这份 正式的')
            q.must(ATTACHED);q.end()
            return '缺凭证'
        q.pop('直接 据此 因此 就 随便')
        if q.pop(REPORT):
            action(q)
            return '不作断言'
        demand(neg in '没 没有 未 不曾 尚未 未曾'.split())
        action(q)
        return '未执行'
    raise Miss()

def question(t):
    q=Input(t.removesuffix('?'))
    context(q)
    q.pop('请 还请 请问 麻烦 需要 需')
    q.pop('核实 核对 确认 查明 检查 查清 询问 问 核实一下')
    q.pop(ROLE)
    q.must('是否 有没有 是不是 到底有没有 能否')
    action(q)
    return '询问'

def affirmative(t):
    q=Input(t)
    context(q);q.pop(ROLE)
    stamp=q.pop('昨日 昨天 刚才 刚刚 昨晚 今早 '+AFFIRM+' 确认 做完了 已确认 证实 确认过')
    if q.pop('收到了 收到 拿到了 取得了 已取得'):
        demand(stamp or '了' in t)
        q.pop('相关的 正式的 这份 对应的')
        q.must(ATTACHED);q.end()
        return '已收件'
    demand(stamp)
    action(q)
    return '已执行'

def planned(t):
    q=Input(t)
    q.pop('先 再 请')
    q.pop(FUTURE+' '+NOW)
    q.must('计划 安排 打算 拟 拟安排 计划安排 准备')
    q.pop(ROLE);q.must(WORK+' '+DATA+' '+TRAIN);q.end()
    return '计划'

def judge(line):
    parts=[t for t in re.split('[,;。\n]+',clean(line)) if t]
    if not 1<=len(parts)<=5:return
    marks=[]
    for t in parts:
        for fn in (statement,question,planned,affirmative):
            try:
                marks.append(fn(t));break
            except Miss:pass
        else:return
    ok=not any(x in ('已执行','已收件') for x in marks)
    return Check(ok,'逐句核对为'+'、'.join(marks)+('，没有已完成的断言。' if ok else '，需查独立的执行或收件凭证。'))
