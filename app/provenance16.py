"""Interpret who relies on what evidence and with what commitment.

Only closed propositions are accepted. A conditional antecedent must have
a non-factual consequent. Mentions do not create receipts. An actual claim
of approval, evidence, action or reliance needs support beyond the first
inspection sheet. Unknown arguments defer to the remaining reviewers.
"""
from dataclasses import dataclass
import re
from equations16 import Check, Input, Miss, demand
from event16 import NOW,FUTURE,WORK,TRAIN,DATA,AFFIRM,CLOSE,ATTACH
from modality16 import PARTY, DOCS
from language12 import clean

ROLES=PARTY+' 主管 班组 外协厂 供方 质量部 采购部 代工厂 客户代表 业务员 质检组 维修组 维修工 操作工 质保 生产部 客户方 技术部 检验室'
ACT=DATA+' '+CLOSE+' '+TRAIN+' '+WORK+' 审核 交接 会签 分工确认 任务交接 签收 见证 签认 审批 评审 结案评审 拆检 封存 隔离 比对 验证 分析 确认 复核 修正 调机 变更 点检 反馈 检定 安全检查 标定 修订 批复 立项 防错检查 自检 专检 首件交接 返工 出货 转序 签字 交付 双签 封条检查 限制流转'
ARG='头件 该批 本批 首件 样品 首检 末件 班组 交班 交接 工具 原因 实物 外观 工装 夹具 刀具 设备 机台 量具 原料 现场 人员 工件 作业指导书 方案 定位销 定位工装 夹紧装置 检具 主轴 根因 磨损 异常 岗前 防错 变更 作业方法 验证方案 质量 现场 抽检 计划 预防措施 临时措施 批次 防错夹具 新版 技术文件 工件抽检 点检表 结案 整改 批量'
DOCS=DOCS+' '+ATTACH+' 记录表 工单 影像 原件 底单 回单 交接记录 处置记录 书面记录 原始凭据 书面结果 验收结果 电子签名 判定意见 审核意见'
OUTCOME='结论 结果 意见 数据 判定 反馈 测试结果 确认结果 复核结论'
ADOPT='采信 引用 采用 认可 使用 采纳 作为依据 作为有效凭证 写入报告 作为前提'
MARK='有效 成立 可行 正确 可用 一致 相符 无误 属实 明确 可靠 通过 达标 合格'
GET='领取 拿到 收到 查到 看到 见到 获得 提供 取得 出具 出示 给出 留下 提交 收回 交回 收齐'
NEG='暂时没有 还未 尚未 还没 未 没有 无 暂无 尚无 未曾 没 未能 尚不 不能 不可 不 不要 先不 暂不 不宜 请勿 不得 不许 不能够 不能确定 不确定 未确定 尚不能 无法'
PAST=AFFIRM+' 之前 上一次 上次 早前 昨天 昨晚 刚才 今早 现已'
WHERE='本次 此次 本单 这次 本件 该件 这个 本批 这批 此处 本栏 这里 当前 这项'
QUERY='是否 有没有 是不是 能否 可否 是或否'
DUE='需 需要 仍需 须 待 等 等待 还需 仍待 要 请 请先 请再 计划 打算 安排 准备 先行 提议 拟 建议'
CONFIRM='确定 核验 核实 查证 确认 核对 查实 检查 认定 考证'
@dataclass(frozen=True)
class Proposition:
    scope:str
    act:str
    quote:str

def topic(q):
    old=q.s
    q.pop(WHERE)
    mark=q.pop(ARG)
    a=q.pop(ACT)
    if not a and mark:
        q.s=old;q.pop(WHERE);a=q.pop(ACT)
    if not a:q.s=old;return ''
    return old[:len(old)-len(q.s)]

def object_of(q,vocab):
    # Both compound nouns and lexicalized documents can start with an action.
    old=q.s
    prefix=topic(q)
    doc=q.pop(vocab)
    if doc:return prefix+doc
    q.s=old
    return q.must(vocab)

def applies(q):
    q.pop('作为 本次')
    q.pop('直接 正式 据此 据实 就此 立即 先 也 继续')
    return q.must(ADOPT)

def report(q):
    old=q.s
    q.pop(ROLES);q.pop('也 早 已经 已')
    receipt=q.pop(GET)
    if receipt:
        q.pop('了 一份 一张 对应的 正式的 相关的')
        return receipt+object_of(q,DOCS)
    q.s=old
    if q.pop('把 将 用'):
        obj=object_of(q,DOCS+' '+OUTCOME)
        q.must('当作 作为 视作 当成 列作 认作 视为')
        q.pop('本次 本单 本批 本件 正式 唯一')
        q.pop('审批 审核 结案 关单 报废 放行 验收 交付 处置 转序 签收')
        q.must('依据 凭据 证据 条件 证明 前提 凭证')
        return '采用'+obj
    if q.pop('有 已有'):
        return '拥有'+object_of(q,DOCS+' '+OUTCOME)
    raise Miss()

def event(q):
    q.pop(ROLES)
    q.pop('确实 已经 已 刚刚 早已 确认')
    if q.pop('完成了 做完 已完成 完成 做了 办完 进行过 办妥 执行了 进行了'):
        a=topic(q);demand(a);return a+'完成'
    a=topic(q)
    if not a and q.pop('签过字 签了字 签了名 签过名'):return '签名'
    demand(a)
    q.pop('已 早已 已经')
    q.must('完成 完毕 有效 结束 执行 到位 办妥 落实 办完 通过 过 了 属实 完成了 过了 结束了 办好了')
    return a

def about(t):
    q=Input(t)
    q.pop(WHERE);q.pop(NOW)
    # A subject document followed by an explicit predicate.
    a=object_of(q,OUTCOME+' '+DOCS)
    query=False
    if q.pop('与 跟 和'):
        q.pop('现场 原始 对方 客户 车间')
        q.must(DOCS+' '+OUTCOME)
    q.pop('现已 已经 已 目前 仍 也')
    query=q.pop(QUERY)
    negative=q.pop(NEG)
    if q.pop('经 由 交 请交 请转交 已交'):
        passive='请' not in t
        q.must(ROLES)
        q.must('签收 签认 批准 核实 批复 审批 核验 证实 确认 盖章 验收 会签 签字 审核')
        if not passive:query=True
    elif q.pop('待补 待提交 待补充 待补交 待签字 暂缺 未到 待确认 待签收 待核实'):
        query=True
    elif not q.pop(MARK):
        applies(q)
    q.end()
    return Proposition('reserve'if query or negative else 'fact',a,t)

def relation(t):
    q=Input(t)
    q.pop('不过 然而 但是 但 却 实际上 其实')
    q.pop(WHERE);q.pop(NOW)
    prep=q.pop('若 如果 假如 倘若 一旦')
    due='' if q.s.startswith('请勿') else q.pop(DUE)
    if due and q.pop(CONFIRM):
        if not q.s:return Proposition('reserve','待核对',t)
        try:
            p=about(q.s)
            if p.scope=='reserve' and any(x in q.s for x in QUERY.split()):
                return p
        except Miss:pass
    q.pop(ROLES)
    neg=q.pop(NEG)
    if neg:q.pop(CONFIRM+' 说 宣称 表示 声称 说明 认定')
    elif not (prep or due):q.pop('确认 确定 认定 证实')
    q.pop(ROLES)
    ask=q.pop(QUERY)
    q.pop('现 现已 也')
    q.pop(PAST)
    q.pop('已 已经')
    if neg or ask or due:
        z=Input(q.s)
        a=topic(z)
        if a and not z.s:return Proposition('reserve',a,t)
    for fn in (report,event):
        u=Input(q.s)
        try:
            pred=fn(u);u.end()
            return Proposition('if' if prep else 'reserve' if due or neg or ask else 'fact',pred,t)
        except Miss:pass
    raise Miss()

def predicate(t):
    q=Input(t);q.pop(WHERE)
    q.pop('然而 但是 但 不过')
    q.pop(NOW)
    future=q.pop(FUTURE)
    due=q.pop(DUE)
    if due:
        if q.pop(GET):a=object_of(q,DOCS)
        else:a=topic(q)
        demand(a);q.end()
        return Proposition('reserve',a,t)
    demand(not future)
    a=topic(q)
    q.pop('这边 目前 现在')
    neg=q.pop(NEG)
    if neg:q.pop('声称 宣称 说明 表示 认定 断言')
    marker=q.pop(PAST)
    q.pop('已经 已')
    if neg in ('暂时没有','没有','无','暂无','尚无') or q.pop('有'):
        act=object_of(q,DOCS+' '+OUTCOME)
    else:
        act=q.must('执行 完成 完毕 办妥 落实 办好 到位 实施 结束')
    demand(neg or marker or a)
    q.end()
    return Proposition('reserve'if neg else 'fact',a+act,t)

def parse(t):
    for fn in (about,relation,predicate):
        try:return fn(t)
        except Miss:pass
    raise Miss()

def assess(text):
    parts=[u for u in re.split('[,;。\n]',clean(text))if u]
    if not 1<=len(parts)<=5:return
    try:
        claims=[parse(t) for t in parts]
        for j,c in enumerate(claims):
            if c.scope=='if':
                demand(j+1<len(claims) and claims[j+1].scope=='reserve')
        facts=[v.quote for v in claims if v.scope=='fact']
        if facts:return Check(False,'原文采用了首检表以外的事实，须核对凭证。原句为“'+'”“'.join(facts)+'”。')
        return Check(True,'仅有要求、条件或保留意见，未获得可以放行的证明。')
    except Miss:return
