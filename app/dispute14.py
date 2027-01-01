"""Audit competing interpretations, keeping disputed clauses visible as manual items."""

from decimal import Decimal
from language12 import clean
from ledger14 import quantities
from scope14 import ORD, positions, flags
from review12 import RISK, OPEN


def alternative(f, board, draft):
    s = clean(f['quote'])
    n = f['section']
    line = clean(draft[n - 1])
    if n != 2:
        if '“' in line and '”' in line and line.count('“') == line.count('”') == 1:
            lhs, right = line.split('“')
            _, rhs = right.split('”')
            if flags(lhs + rhs, '问 例 假设 拟 准备 字样 别写 不得写 不要写') and not flags(
                lhs + rhs, '已经 现已 实际 已经批 放行 已 完成 通过 签字 关闭'
            ):
                return '引号内容可能只是拟写或提问。核实陈述人和执行状态。'
        return
    kind = f['field']
    refs = [positions(m, len(board.points)) for m in ORD.finditer(s)]
    if (
        kind == '批次或客诉'
        and not flags(s, '件 客户 客诉 批 全检 抽样 反馈 返 率 投诉 全数 抽检 样本')
        and flags(s, '格 笔 行')
    ):
        return '测点单位可能被误解为批量样品数量，待核对。'
    if kind == '测点引用' and not any(j is None or not 1 <= j <= len(board.points) for j in refs):
        if flags(s, '末 首 头 上行 下行 最后') and any(v in board.x for v in quantities(s)):
            return '序位旁有实测值，原表中存在同值。核对序位与读数的分界。'
        if s.count('第') >= 2 and flags(s, '两处 两行 两个') and '第' in s:
            return '需复核并列序号与总数，不能把数量当成点号。'
    if kind == '实测' and f.get('claimedUm') is not None:
        v = Decimal(str(f['claimedUm']))
        p = board.index.get(f.get('point'))
        if p and '厘米' in s and v * 10 == p.x:
            return '采用厘米为单位时数值与原表相符，请复核单位。'
        if flags(s, '差 余 偏 多 少 低 高 里头 外 相隔 离 近 距') and not flags(
            s, '实测 读数 量得 测得 读到 量出'
        ):
            if flags(s, '最小 最大 极差') and v == max(board.x) - min(board.x):
                return '数值等于原表极差，不能直接当作实测。'
            candidates = [p] if refs and p else board.points
            if v > 0 and any(v in (abs(q.x - q.low), abs(q.high - q.x)) for q in candidates):
                return '数值匹配端点差，原测量关系有歧义，需确认对应测点。'
    if kind in ('下限', '上限') and flags(s, '无 没有 没') and flags(s, '一项 一处 一点'):
        if kind == '下限' and all(p.x >= p.low for p in board.points) and flags(s, '跌破 低于 低过'):
            return '原表无下越限，需复核否定范围。'
        if kind == '上限' and all(p.x <= p.high for p in board.points) and flags(s, '突破 高于 超过'):
            return '原表无上越限，需复核否定范围。'
    if (
        kind == '区间'
        and flags(s, '剩余 其余 余下')
        and flags(s, '没 未 无')
        and flags(s, '贴边 碰边 触限')
        and not any(p.state.startswith('触') for p in board.points if p.key == f.get('point'))
    ):
        return '须先确定“其余”的集合范围，复核是否有触限点。'


def resolve(f, board, draft):
    why = alternative(f, board, draft)
    if not why:
        return f
    return dict(f, field='语义歧义', prior=f, verdict=OPEN, actual=why)
