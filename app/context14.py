"""Frame-level scope checks shared by measurements and action evidence."""

import re
from fractions import Fraction
from language12 import clean, count
from matrix14 import MAG, ext, literals
from scope14 import flags
from certificates14 import proof, eligible
from review12 import OPEN, RISK


def modality(text):
    """Only suppress a prior inference for a single unambiguous speech act."""
    s = clean(text).strip('。.!！')
    if flags(
        s,
        '但是 不仅 反而 却 然而 实际 事实上 只是 仍然 随后 确已 刚刚 已经 业已 由此 因此 所以 了 现已 并且 确实 已有 查明 证实',
    ) or re.search('[,;，；。]', s):
        return None
    if flags(s, '切勿 勿写 别写 禁写 不得写 禁止写 别填 别说 不可写 不可说'):
        return '这是对文稿的禁止性要求'
    if flags(s, '尚不 暂不 暂时不 不能 未能 不宜 还不 无法 未曾 先不') and flags(
        s, '归因 定性 断言 判定 签认 授权 确认 定责 下结论 结案'
    ):
        return '否定或暂缓认定'
    if flags(s, '宜 建议 拟 计划 准备 考虑 需要 请 应当 最好 须 ') and not flags(
        s, '不宜 不须 已 刚 完成 通过 批准 允许 授权 免验 免复测'
    ):
        return '建议或要求，待执行后附凭证'
    return None


def action_hint(n, t):
    if modality(t):
        return False
    if n != 3:
        return True
    s = clean(t)
    if flags(
        s,
        '免 仅 只 用不着 略过 跳过 不必 不用 无需 不复 不测 不再 不量 已 了 昨 之前 已经 完 毕 好 刚 放行 转序 正在 入库 放入 收到 签到 确认 实施 复检过 交付',
    ):
        return True
    # A negative position observation is a measurement, not a completion claim.
    if (
        flags(s, '没 未 不在')
        and flags(s, '触 碰 贴 边 界 超出')
        and not flags(s, '复测 复量 隔离 验 收 料 批 客户')
    ):
        return False
    if (
        flags(s, '需 须 拟 待 应 申请 计划 建议 请 暂缓 要求')
        and flags(s, '隔离 复测 复检 复量')
        and not flags(s, '两处触限 两个触限 只 免 漏 代替 触限点 跳 解除')
    ):
        return False
    return True


def facts_for_actions(t, n):
    for c in re.split('[;；。]', t):
        if (
            not eligible(c)
            or modality(c)
            or flags(
                c,
                '拟 计划 可能 目标 争取 预计 提议 预期 要求 以便 应当 建议 应在 需 待 之后 方可 必须 假如',
            )
        ):
            continue
        if (
            n == 7
            and flags(c, '培训 考核 答题 测验 小测 考试 试卷 收卷')
            and flags(c, '通过率 及格率 全对 全部及格 全部过关 无人 不及格 答错 参加完 正确率 全员通过')
            and flags(c, '已 刚 全员 所有 班 没有 无人 了 昨天 参加完 实际')
        ):
            yield proof(n, c, '考核结果', '需补充培训和考核记录', [])
        if (
            n == 4
            and flags(c, '查实 查明 认定 确实 确认就是 实锤 已证实 已排除 证据表明 试验否定 试验排除')
            and not flags(c, '没有 未 不 仍需 待 是否 不能 如果 下一步 如何 之前 再 先去 先查 请 问')
        ):
            if flags(c, '是 为 原因 引起 造成 所致 导致 就在 来自 排除'):
                yield proof(n, c, '归因结果', '需要独立调查或排除试验原件', [])


def scoped(P, t):
    """Track reference frame and its complement. Do not propagate truth between sections."""
    allpts = tuple(P)
    N = len(P)
    active = allpts
    outer = ()
    pair = None
    for c in re.split('[。;；,，]', t):
        if not eligible(c) or flags(c, '约 等待 好像 也许 可能 如果 大概 似乎 不一定 在哪'):
            continue
        area = re.search(r'(前|头|末|后)(' + MAG + r')个?(?:尺寸|测点|项|点|行|格|笔|处|个)', c)
        if area:
            k = count(area[2])
            if k and k <= N:
                active = P[:k] if area[1] in ('前', '头') else P[-k:]
        if N > 2 and flags(c, '头尾 两头 首尾 首末 头和尾 头跟尾 首和末 第一和最后'):
            outer = (P[0], P[-1])
            active = outer
        elif (
            outer
            and flags(c, '其余 另 剩下 余下 中间')
            and not flags(t, '排序 从小到大 从大到小 由小到大 由大到小')
        ):
            active = P[1:-1]
        if flags(c, '头一对 第一对 头两处 开头两个 最前两个 前两行 头两笔'):
            pair = P[:2]
        if flags(c, '末一对 末两处 最后两个 后两行'):
            pair = P[-2:]
        if (
            pair
            and len(pair) == 2
            and flags(c, '先 后 排在')
            and flags(c, '大的 小的 较大 较小 更大 更小')
            and not flags(t, '排序 重排 按大小 调换 重新排')
            and not flags(c, '比 量过 排查 不 先看 后看')
        ):
            prefer = flags(c, '大的 较大 更大')
            last = flags(c, '后头 后面 后一 第二个 第二笔')
            first = flags(c, '前头 前面 前一 第一个 第一笔')
            if (
                last != first
                and pair[0].x != pair[1].x
                and ((pair[1].x > pair[0].x) != (prefer == last))
            ):
                yield proof(2, c, '原表先后', f'该对实测按行依次为{pair[0].x}、{pair[1].x}微米', pair)
        if (
            len(active) >= 2
            and outer
            and active == P[1:-1]
            and flags(c, '另 其余 剩下 中间 余下')
            and flags(c, '都 均 全')
            and flags(c, '限内 带内')
            and not flags(c, '不 没 不是 除外 除去 未 无 否 只有')
        ):
            m = re.search('(' + MAG + ')个?(?:测点|个|项|笔|点|行|处|格)', c)
            if (not m or count(m[1]) == len(active)) and any(p.state != '严格限内' for p in active):
                yield proof(2, c, '余集状态', '，'.join(p.key + p.verdict for p in active), active)
        if (
            flags(c, '越限点 触限点 严格限内')
            and flags(c, '分别 共 合计 数量 点数 处数')
            and not flags(c, '至少 不止 最多 不足 不 少于 约 大概')
        ):
            m = re.search('(越限点|触限点)(?:共|合计|为|有)(' + MAG + ')[处个项笔点]', c)
            if m and count(m[2]) and len(active) == N:
                actual = sum(p.state.startswith(m[1][0]) for p in active)
                if actual != count(m[2]):
                    yield proof(2, c, '全表状态数量', f'{m[1]}为{actual}处', active)


def qualify(board, draft, f):
    if f['verdict'] != RISK or f.get('authority') in ('certificate', 'direct'):
        return f
    n = f['section']
    c = clean(f['quote'])
    t = clean(draft[n - 1])
    k = f['field']

    def uncertain(why):
        return dict(f, prior=f, actual=why, field='语境待核', verdict=OPEN)

    if n != 2:
        m = modality(t)
        if (
            m
            and k
            in (
                '证据范围',
                '执行状态核证',
                '签字凭据',
                '执行凭据',
                '归因结论',
                '归因结果',
                '授权事实',
                '前提凭证',
            )
            and not flags(t, '全批 整批 放行 转序 免检 免测 免除 免复 已完成 客户')
        ):
            return uncertain(m)
        return f
    if k in ('区间', '上限', '下限', '端点状态', '逐点居中', '中心位置', '实测'):
        if (
            flags(c, '中心 中值 中线')
            and flags(c, '差 比 间隔 每隔 相邻')
            and not flags(c, '读数为 测得 实测为 低于下限 高于上限')
            and k in ('逐点居中', '中心位置')
        ):
            return uncertain('中心之间的差不能当成逐点居中')
        if (
            flags(t, '最大值 最小值 最大实测 最小实测 最高点 最低点')
            and re.search('(前|头|末|后)(' + MAG + ')个?(尺寸|测点|项|点|行|格|笔|处|个)', t)
            and not flags(c, 'm 第')
            and flags(c, '最大 最小 最高 最低 首 末 尾')
        ):
            return uncertain('极值需要按描述范围选取后再与另一组核对')
    return f
