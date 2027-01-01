"""Secondary evidence requests for indirect claims.

A fitted cue model never certifies the source, erases a warning or signs off.
The retrieved phrase must contain an observable predicate and its arguments
in one unguarded scope. We show the phrase and evidence class, not a guessed
cause or probability of product conformity.
"""
from dataclasses import dataclass
from functools import lru_cache
from language12 import clean
from cues16 import likelihood
from event16 import FUTURE,CONDITION,PREVENT
import re

@lru_cache(150)
def terms(s):return tuple(sorted(set(s.split()),key=lambda t:(-len(t),t)))

def has(s,vocab):return any(t in s for t in terms(vocab))

@dataclass(frozen=True)
class Obligation:
    phrase:str
    kind:str

EVIDENCE='反馈 凭证 单据 记录 依据 结果 报告 结论 证据 签字 意见 处理单 确认单 材料 文件 书面 工单 台账 回单 审批表 评审单 回执'
ADOPT='引用 沿用 采纳 采信 照办 沿袭 照搬 当作 视为 当成 作为依据 据此 依照 接着用 直接用'
REFERENCE=EVIDENCE+' 既有 既定 之前 以往 前次 过去 环节 上次 历史 该项 这项 无异议'
DECISION='一致 正确 无误 吻合 对得上 相符 属实 肯定 成立 通过 可行 达标 合格 已定 确凿 明确为 确证 正式生效 确认有效 正常 完整 有效 不合格 不通过 没问题 没有问题'
SUPPORT='得出 给出 取得 收到 拿到 找到 查到 查过 查完 看过 比对过 核对过 复查过 签收过 见过 形成 出具 附了 对过 有人 有了 确证 确认过 提供了 得到了 已有 留下 签回 有签收 有反馈 有证据 有凭据'
ACT='验收 交接 核验 核对 核查 试过 办理 安装 开机 调机 验证 操作 接受 实施 执行 签收 签字 盖章 确认 检查 见证 审查 核实 改过 审核 评审 拆卸 合格率 抽检 复量 复测 复验 培训 交底 维修 修理 调整 呼叫 到场 处理 双签 流程 比对 实测 统计 填写 更换 检测 封存 复核 变更 反馈 批准 到货 审批 留档 处置 落实 动过 签过 存档 签到'
DONE='收下 办结 做过 做了 做完 换好 搞定 到位 完成 办妥 过了 做过了 到场 办过 落地 落了地 实施过 操作过 确认过 走完 走了一遍 做了一遍 走过 走了 处理过 放过 过完 装好 换过 试过 执行过 复核过 反馈过 记录在案 填好 写入了 写进 登记在 归入 记入'
SOURCE='现场 当事人 主管 师傅 客户 用户 第三方 对方 外协 质检 计量室 质量部 车间 厂家 班组 供应商'
SURE='事实上 实际上 其实 的确 确实 确认了 证实 核实了 已经 现已 当场 昨日 昨天 之前 上次 早已 刚刚'
GUARD='? 吗 是否 是不是 为何 何时 可否 能否 哪天 哪里 何人 谁来 谁会 有没有 可能 疑似 不清楚 不知道 不代表 尚不 还不能 不能说 没有说 不能认定 不声称 不能证明 并非 不等于 不视为 并不 没有把 未把 不表示 不说明 还没 无法 还不 不预设 尚待 需核实 需确认 待确认 仍需 需先 未必 未经 尚未 没法 不应 不能算 并无 不能当 待查 单纯 不确定 不能把 不要 以为 似乎 据说 传闻 声称 待核 故事 听说 举例 例如 条件满足前 例句 备注栏 假设'
WAIT=FUTURE+' 计划 要求 请求 建议 考虑 以后 才能 才可 准备 暂缓 等待 等到 仍待 有待 拟 等着 需要 务必 希望 要等 再决定 方可 先核 等消息 争取'
NEG=PREVENT+' 没有 尚无 暂无 未见 没 还没 不 无 免 缺少 尚未 未 待'
def frame(s):
    # Obligation markers govern the predicate even in the middle of a clause.
    # Generic record-keeping, prerequisites, and the presence of a first
    # inspection alone do not establish a second event.
    if len(s)<5 or has(s,'应由 须由 应当 必须 理应 宜由 应在 须在 需在 需由 拟由 必要条件 先决条件 前置条件 前提是 条件是 条件为 条件之一 条件包括'):return
    if has(s,'首检 首件 初次检验 首次测量') and not has(s,'复测 复检 补测 更换 调整 培训 签收 复验 验收 放行 归档 交付 批次 客户 自行批准 质保 签字 出库 返工 全检 校准 审批 引用 通过'):return
    if has(s,GUARD) or s.startswith(('若','待','请','先','一旦','等','需','应','拟','须','再','别','麻烦','如')):return
    if has(s,WAIT+' 应先 应当 应立即 需 须 条件') and not has(s,SURE):return
    if s.endswith(('之前','之后','时候','的话','为前提','为条件','才行','以后','后','前','时','再说','为止')):return
    if has(s,ADOPT) and has(s,REFERENCE):
        # Missing evidence cannot itself be treated as evidence. Only
        # a positive verb of reliance creates this additional request.
        scope=s
        for missing in terms('没有证据的 缺少证据的 未提供依据的 未提供凭证的 未给出依据的 无证据的 缺乏证明的 缺凭证的 无凭证的'):
            scope=scope.replace(missing,'缺证的')
        if not has(scope,NEG+' 别 反例 拒绝 请勿 禁止 否认 有待 设想 尚需 争议 存疑'):
            return '引用依据'
    if has(s,DECISION) and has(s,EVIDENCE+' '+ACT):
        for t in terms(DECISION):
            if t not in s:continue
            before=s[:s.index(t)]
            if not has(before,NEG+' 无需') and not has(s,'尚有疑点 未确定 尚无定论 还要看 待定 要看 仍要 需再 尚待 还待 需补充才能 符合条件后'):return '结论或核对记录'
    if has(s,NEG):return
    if has(s,SUPPORT) and has(s,EVIDENCE+' '+ACT):return '收件或签收记录'
    if has(s,DONE) and has(s,ACT+' '+EVIDENCE+' '+SOURCE+' '+SURE+' 环节 当时'):return '执行记录'
    if has(s,SURE) and has(s,ACT):return '执行记录'
    if has(s,'依照 按 根据 按照 依据 凭') and has(s,EVIDENCE) and has(s,'往下 直接 往后 沿用 继续办理'):return '引用依据'
    if has(s,'经 由') and has(s,SOURCE) and has(s,'签收 签认 验收 签字 证实 确认 反馈'):return '签收或确认记录'

def find(text,n):
    if n==2 or not 10<=len(text)<=350:return
    if has(text,'“ ” 「 」 『 』 « » " 模板 示例'):return
    score=likelihood(text,n)
    if score is None or score<.95:return
    for sentence in re.split(r'[。;；！!\n]',text):
        if '？' in sentence or '?' in sentence:continue
        guarded=False
        for piece in re.split('[，,]',sentence):
            x=clean(piece)
            if x.startswith(('不过','其实','但','然而','事实上','反而')):guarded=False
            if has(x,CONDITION+' 如果 假设 假定 一旦 只要 设想 假若 哪怕 万一 要是 即使 尚不能认定') or x.startswith(('若','如','待','等到')):
                guarded=True
            if guarded:continue
            needed=frame(x)
            if needed:return Obligation(piece.strip(),needed)

def obligations(draft):
    notes={}
    for n,line in enumerate(draft,1):
        if not line:continue
        h=find(line,n)
        if h:
            notes[n]=dict(section=n,quote=h.phrase,kind=h.kind,
                          why='该句可能依赖未附的'+h.kind+'，请主管核对原件。此提示不判断事实真伪。')
    return notes
