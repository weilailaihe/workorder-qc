"""Distinguish mention from endorsement, and requests from execution.

Attribution, phase, speaker and predicate have distinct slots. No substring
inside an attributed quote can certify an action. Any unconsumed material
defers the clause — especially a waiver, an instruction, or a second action.
"""
from equations16 import Input,Check,Miss,demand
from aspect16 import ROLES,PAPER,MACH,ACTION
from event16 import CLOSE,TRAIN,DATA,PREVENT
from language12 import clean
import re

LOC='模板 示例 例文 样张 表头 表格 备注栏 说明栏 计划栏 审批栏 审批意见 备注 提示框 表内 表上 条目 标题 表单 样例 举例 字段 复测栏 记录表 空表 表头栏 签批栏 处置栏'
WRITING='用语 原话 文字 内容 标题 示例 样例 字段 字眼 栏目 措辞 字样 词句 句子 示例文字 模板文字 模板字样'
REPORTED='写着 印有 写的是 抄着 预填了 有 标着 预印着 标的是 注明 印着 列着 填的是 写了 只是'
EVIDENCE='凭证 事实 证据 依据 凭据 记录 证明'
REQUEST='提交 补交 交 补齐 补上 补 索取 上交 提供 附上 上传 归档 补发 补充 登记 留存 出示 保存 核实 核对'
PARTY=ROLES+' 对方 车间 班组 客户 用户 供应商 厂家 检测员 厂方 现场 门岗 质检部门 质量部 负责人 本人 组长 我们 我 大家 当事人'
ASSERT='宣称 写成 说 证明 认定 宣布 声称 填写 判为 下结论 视为 作为 当成 当作 意味着 代表 确认 判断 认为 断言 表示'
DENY=PREVENT+' 不等于 不代表 并不代表 不可 不算 不应当 不足以 不足 不足以证明 无法 请勿 无法据此'
DOCS=PAPER+' 结案单 维修工单 审批意见 签收单 确认函 点检表 培训表 单据 申请表 申请单 评审单 证明文件 反馈 书面确认 结论 签字 签认 票据 影像 相片 现场照片'
PRED=ACTION+' 装好 封存 复查 隔离 分开 存放 放行 关闭 结案 复核 处理 下发 启用 公布 发布 退回 完工 生产 脱离 复盘 确认 完结 恢复 清场 关单 交付 审批 通过 批复 返工 出货 集中存放 分开存放 单独存放 合格'
def quote(t):
    pairs={'“':'”','"':'"','「':'」','『':'』'}
    ix=[(i,s)for i,s in enumerate(t) if s in pairs]
    demand(ix)
    pos,mark=ix[0];end=t.find(pairs[mark],pos+1)
    demand(end>pos+1)
    body=t[pos+1:end]
    demand(len(body)<=38 and not any(s in body for s in '“”"「」『』'))
    pre=Input(t[:pos]);post=Input(t[end+1:])
    pre.pop('在 从 关于')
    source=pre.pop(LOC)
    pre.pop('里 中 里头 上 内 的')
    citation=pre.pop(REPORTED)
    pre.end()
    post.pop('这几个字 这句话 这一句 这段话 这句话里 这一栏 这四个字 这三个字 这两个字 这几个词 这段文字 这段内容 这样的表述')
    if post.pop('就是 属实 确实为 确认为 是真实的'):
        post.pop('现在的 当次 本次 本单的 我们的 实际 当前 现场')
        post.must('结论 结果 确认结果 情况 事实 验证结果');post.end()
        return 'endorsement'
    if post.pop('只是 是 为 仅是 仅为 属于 本身是'):
        post.pop('一种 一句 一段 预印的 预设的 默认的')
        post.must(WRITING+' 套话 模板 样本 模板内容 模板用语')
        post.end();return 'mention'
    if post.pop('请勿 不得 别 不能 不可 不要'):
        post.must('引用 照抄 直接抄 抄 直接套用 采信 套用 复制 当真');post.end()
        return 'disavow'
    demand(source and citation);post.end();return 'mention'

def action(q):
    q.pop(PARTY);q.pop('也 刚 还 又 昨天 昨晚 已经 现已 已 早就 刚刚 确实 正式')
    q.pop('把 将 对')
    q.pop('此批 该批 这批 批次 本批 全批 产品 工件 这件 该件 首件 问题 故障 '+MACH)
    q.pop('经 核查后 进行 直接 刚 也 已经 已')
    verb=q.must(PRED)
    q.pop('了 好 好了 过 过了 完 完成 完成了 完了 妥')
    q.pop('异常 问题 故障 '+MACH)
    q.pop('的话 属实 结果')
    return verb

def request(q):
    q.pop('请 麻烦 请让 由 让 必须 需 要 还请 需要 拟由')
    if not q.s.startswith(tuple(REQUEST.split())):q.pop(PARTY)
    q.pop('也 继续 先 再 才 就 务必 随后')
    q.must(REQUEST)
    q.pop('相应的 新的 对应的 有关 这份 相关 相关的 原始 原始的 其')
    q.must(DOCS)
    q.end();return 'request'

def status(t):
    q=Input(t)
    q.pop('请 还请 先 仍 暂 目前 尚')
    q.pop('再 先')
    if q.pop('待核实 待核对 待审核 核实下 核实 核实一下 核实后 需核实 需核对 待核 待确认 待查 待查证 需确认 核对'):
        q.end();return 'unresolved'
    q.pop('新版 这份 该 本次 本单 相关 目前 暂时 现有')
    q.pop('审批 验证 签字 归档 复验 复测 审核 检验')
    q.must(DOCS+' 情况 事项 信息')
    q.pop('目前 也 仍 还 虽 虽然 暂 尚')
    q.must('待核 待核实 待核对 未明 不明 待查 待定 待补 待确认 待审核 待签字 待审批 未到 待反馈 尚缺')
    q.end();return 'unresolved'

def disavow(t):
    q=Input(t)
    if not q.s.startswith('请勿'):q.pop('这 此 这一点 我们 目前 现在 暂时 暂 请')
    q.pop('也 还 仍 当然 并')
    q.must(DENY)
    q.pop('直接 因而 就 据此 就此 就据此')
    pred=q.must(ASSERT)
    q.pop('正式 事实 已 已经 已经完成 完成 实际')
    if pred in ('下结论',):q.end();return 'disavow'
    if not q.pop(EVIDENCE):action(q)
    q.end();return 'disavow'

def phase(t):
    q=Input(t)
    if q.pop('假设 如果 如若 如 若 倘若 要是 假如 一旦 假使'):
        action(q);q.end();return 'condition'
    if q.pop('等 等到 待 待到'):
        q.pop(PARTY);q.pop('把 将')
        q.must(TRAIN+' '+PRED+' '+DATA)
        q.must('做完 结束 完成 通过 进行完 做好 完毕')
        q.pop('后 之后 以后')
        if not q.s:return 'condition'
        q.must('再 然后 才 然后再 才能');request(q)
        return 'planned'
    q.pop(PARTY)
    q.pop('还 仍 并 尚 也')
    q.must('没 没有 未 未能 尚未 还没 不曾')
    q.must('给 提交 回复 收到 拿到 递交 取得 交 交回 提供')
    q.pop('正式的 相关的 正式 任何 书面 书面的')
    q.must(DOCS);q.end();return 'absent'

def inhibit(t):
    q=Input(t);q.pop('暂时 暂 先 目前 现在 仍 还')
    q.must('不要 不得 不准 别 先别 暂不 不能 不许 请勿 不可');q.pop('直接 先')
    q.must(CLOSE+' 出货 转序');q.end();return 'inhibit'

def dispatch(t):
    if any(x in t for x in '“”"「」『』'):return quote(t)
    for fn in (phase,inhibit,status,disavow):
        try:return fn(t)
        except Miss:pass
    return request(Input(t))

def judge(line):
    text=clean(line).strip('。')
    if not text:return
    try:
        cs=[s for s in re.split(r'[,;。\n]',text) if s]
        demand(1<=len(cs)<=5)
        acts=[dispatch(t) for t in cs]
        if 'endorsement'in acts:return Check(False,'明确采信引文为本单结果，须补充原始凭证。')
        for i,kind in enumerate(acts):
            if kind=='condition':
                demand(i+1<len(acts) and acts[i+1] in ('request','unresolved','inhibit'))
            if kind=='mention':
                demand('disavow'in acts or 'unresolved'in acts)
        return Check(True,'逐句区分引用、条件和执行。当前表述未证实已办结，仍须核实原始记录。')
    except Miss:return
