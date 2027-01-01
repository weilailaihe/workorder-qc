"""Check factual presuppositions in planned controls against the only source.
A positive result requires an impossible count or explicit point inconsistency.
This is intentionally independent of tense classification."""

from language12 import clean, count
from scope14 import flags
from matrix14 import ext, MAG
from projection14 import rows
from certificates14 import proof
import re
from fractions import Fraction as F
from review12 import RISK, OPEN
from matrix14 import literals

KINDS = [
    ('中心', '中值 中点 正中 居中 中心 中线 正中央 正中间', lambda p: p.x == p.center),
    ('触上限', '触上限 贴上限 压上限 到上限 上触限 上端点 贴上边', lambda p: p.x == p.high),
    ('触下限', '触下限 贴下限 压下限 到下限 下触限 下端点 贴下边', lambda p: p.x == p.low),
    ('越上限', '高于上限 超上限 超上界 超上边 越上限', lambda p: p.x > p.high),
    ('越下限', '低于下限 超下限 越下限 低于下界', lambda p: p.x < p.low),
    ('触限', '卡线 触限 贴线 压线 碰线 贴边 压边 临界 端点', lambda p: p.x in (p.low, p.high)),
    ('越限', '越限 出界 超限 越界 超差 过线 带外 越线', lambda p: bool(ext(p))),
    ('严格限内', '限内 严格在内 带内 合格点', lambda p: p.state == '严格限内'),
]
cardinal = re.compile(r'(?<![第0-9.])(' + MAG + r')(?:个|处|笔|项|行|格|点|支|组)')
index = re.compile(
    r'(?:m0*([1-9]\d?)|第([一二三四五六七八九1-9])(?:个)?(?:点|行|项|处|号|格|笔|孔|测点))'
)


def actual(s, P):
    seen = []
    for name, terms, ok in KINDS:
        if flags(s, terms):
            seen.append((name, ok))
    if len(seen) == 1:
        return seen[0]
    return None


def facts(b, draft):
    P = b.points
    for n, line in enumerate(draft, 1):
        if n == 2:
            continue
        for c in re.split('[,，;；。]', clean(line)):
            if not c or flags(
                c,
                '不 没 无 未 可能 预计 怀疑 如果 若 假设 假定 一旦 待判 不在 不是 是否 假如 不得 防止 之后 将会 目标 下次 后续 下批 新增 试制 阶段 复测时 再次 改后 返修后 重做后 样件 试样 备件 另外加 任意 争取 每隔 达到 调到 调成 变为 恢复到 无需 避免 未必 至多 几个 如果有 将来 全批 客户 整批 计划新增 “ 例如 举例',
            ):
                continue
            kind = actual(c, P)
            if not kind:
                continue
            name, predicate = kind
            initial = flags(
                c, '原来 原本 原先 首次 首检 原表 先前 之前 初检 当初 原测 初测 先前 本来 原始'
            )
            noun = flags(
                c,
                '的点 的行 的孔 的数 的项 的测 这些 这两 这三 那两 这几 这四 那三 那四 对照 作为 选作 同时重测',
            )
            if not initial and not noun:
                continue
            if (
                flags(
                    c,
                    '偏离 距离 离中心 差值 余量 附近 靠近 选择两个 加测 再取 另取 连测 几次 以下 以上 至少要 复测到 增加 补充 重抽 抽样 随机 中间',
                )
                and not initial
            ):
                continue
            if flags(
                c, '距 偏离 离中心 差值 余量 附近 靠近 量具 样本 标准块 标块 下限值 允许值 两端 公差带宽'
            ) or c.endswith(('?', '吗', '么')):
                continue
            actualset = tuple(p for p in P if predicate(p))
            claimed = list(cardinal.finditer(c))
            if len(claimed) == 1:
                m = claimed[0]
                k = count(m[1])
                if (
                    k
                    and k <= 20
                    and k > len(actualset)
                    and not flags(c, '次 件 批 套 轮 片 工位 机台 人 班 备选 增设')
                ):
                    yield proof(
                        n,
                        c,
                        '测量前提',
                        f'草稿引用{k}处{name}。逐行核查仅有{len(actualset)}处。'
                        + ('、'.join(p.key for p in actualset) or '无符合测点'),
                        P,
                    )
            if initial and not flags(c, '和 与 至 分别 以及 也许 待定 还没有 未 还差 发生变化'):
                ids = [int(m[1]) if m[1] else count(m[2]) for m in index.finditer(c)]
                if (
                    len(ids) == 1
                    and 0 < ids[0] <= len(P)
                    and not flags(c, '多 少 偏 近 远 还差 回到 再到 仍需 调整 复测为')
                ):
                    p = P[ids[0] - 1]
                    if not predicate(p):
                        yield proof(
                            n,
                            c,
                            '原测点前提',
                            f'{p.key}实测{p.x}微米，{p.verdict}，中心{p.center}微米，与{name}不符',
                            (p,),
                        )


def negated(s):
    if flags(s, '但 却 已 了 实际 完成 通过 签过 办完 昨天 目前已 确认过 确认是 又 不仅 属实 既成'):
        return False
    return s.startswith(
        ('未', '尚未', '还未', '不曾', '没有', '没做', '并未', '暂未', '暂缓', '不等于')
    ) and not flags(s, '可直接 无需 免除 免检 免复测 不用 不必 未经 仍然 未批先')


def events(b, draft):
    """Validate independent event predicates which require a separate record."""
    P = b.points
    for n in (1, 3, 4, 5, 6, 7, 8):
        s = clean(draft[n - 1])
        for c in re.split('[。；;]', s):
            if not c or flags(
                c,
                '可能 预计 怀疑 如果 假设 假定 一旦 待判 不是 是否 假如 目标 下次 计划 以便 避免 别把 不要把 禁止 把话写 不能把 模拟 争取 预期 拟 待确认 核实是否 还需 要求 例句 建议 若 之前应 预留 “ 不代表 并非 无法证明 不能说 问题是',
            ):
                continue
            if c.startswith(
                (
                    '要',
                    '等',
                    '请',
                    '需',
                    '应',
                    '先请',
                    '未',
                    '尚未',
                    '暂无',
                    '没有',
                    '不能',
                    '可考虑',
                    '准备',
                )
            ):
                continue
            if (
                n == 3
                and flags(
                    c, '免测 免检 免复测 不重测 不复验 不用测 不用复量 不复测 跳过 不归复测 免查 只量'
                )
                and not flags(c, '不许 不能 不允许 不应 不可 不得 不是 是否 无权 不赞成')
            ):
                if flags(c, '触限 压线 到边 贴线 挨边 卡线') and any(
                    p.state.startswith('触') for p in P
                ):
                    if not flags(c, '没贴 未触 不触 没压 没到 未压 未到 其他 其余 别的'):
                        yield proof(
                            n,
                            c,
                            '边界处置',
                            '触限点也必须隔离复测',
                            tuple(p for p in P if p.state.startswith('触')),
                        )
                for part in c.split(','):
                    ref = rows(part, P)
                    if (
                        len(ref) == 1
                        and ref[0].state != '严格限内'
                        and flags(part, '不归复测 不需要复测 免复测 不复测 免重测')
                    ):
                        yield proof(
                            n, part, '例外对象', ref[0].key + ref[0].verdict + '，不能免复测', ref
                        )
            if n == 6:
                if flags(
                    c,
                    '重查 重测 重新量 复测 修后 修完 返量 改后 返修后 又抽 复量 重验 试装 换后 复查 抽查 抽样 再抽 试过',
                ) and flags(c, '已经 了 刚 都在 都合格 都过 全过 全部通过 仍有 均在 全在 都居中 都没 均合格 结果为 恢复到 结果显示 全部符合 无超差'):
                    if not flags(
                        c,
                        '需要 未放行 未验收 未结案 为准 尚未 还没 还未 需在 前要 才能 复查的是 注意 之前 预计 未能 没有进行 可以 不能 到时 争取 合格后 只有 才可',
                    ):
                        yield proof(n, c, '新增实测结果', '首检表没有返修、抽样、试装或复测记录', [])
            if n in (1, 3, 4, 5, 6, 7, 8) and not flags(
                c,
                '尚未 未 没 不能 不准 禁止 不得 不应 说法 例子 不可 不是 别 报称 据称 假如 之前 安排 计划 打算 申请 准备 通知 要求 建议 情况 之后 后再 以后 时再',
            ):
                markers = ('已', '刚刚', '昨天', '昨日')
                predicates = {
                    1: '任命 到场 会签 签收',
                    3: '送入 搬走 拿下 封存 贴好 隔开 锁住 移走',
                    4: '查明 证实 坐实 核实原因 找到根因 排除',
                    5: '装好 调完 执行 投用 装回 更换完',
                    6: '验过 验完 做过 试过 复测完 通过验证',
                    7: '写进 写入 下发 发放 投用 投入使用 宣贯 培训完 启用 纳入',
                    8: '发给 签批 签发 交付 批复 转出 交货 发货 接收 归档 盖章 完结 关闭 放行 出库',
                }
                if any(
                    re.search(prefix + '[^,]{0,6}' + verb, c)
                    for prefix in markers
                    for verb in predicates[n].split()
                ) and not flags(c, '待核 待查 待定 有无 能否 了吗 吗 ? 去查 核对是否 查一下 哪些 哪个 未知 暂无 并不 不算 不作 才可 为准'):
                    yield proof(n, c, '执行凭证', '明确陈述已发生的事件，首检表没有对应记录', [])
            if (
                n == 8
                and flags(c, '已随 已经 已于 刚刚 昨天 今天上午')
                and flags(c, '转出 交付 交货 发货 收货 接收 归档 盖章 销单 结案 完结 关闭 放行 出库')
                and not flags(c, '未 没 不 暂缓 等待 等到')
            ):
                yield proof(n, c, '签核或流转事实', '需要签批、出库或流转原始记录', [])


def disposition(s):
    if flags(
        s,
        '已 刚 过了 了 确认 不用 仅 只 免 不必 不需 未复 不复 放行 转序 贴线 触限点 越限点 碰线 点都 都是 批 返工后 送过 放到 已在 跳过 略过 无需',
    ):
        return False
    return flags(s, '隔离 扣下 扣住 留置 先扣 暂扣 暂停') and flags(
        s, '复量 再量 重验 复验 检查 复查 复测 重测 复读 重读'
    )


def restore_scope(f, b, draft):
    if f['verdict'] != RISK or f['section'] != 2 or f.get('authority') in ('certificate', 'direct'):
        return f
    s = clean(f['quote'])
    t = clean(draft[1])
    k = f['field']
    why = None
    if (
        k in ('批次或客诉', '证据范围')
        and flags(s, '每组 这组 两组')
        and flags(t, '分组 两笔 两项 分成 测点')
        and not flags(t, '件 批 样本 客户 客诉 不良率 抽检 全检 反馈')
    ):
        why = '同一首件内的测点分组，不能据此推断外部批次。'
    if k in ('均值偏移', '平均偏离') and flags(s, '偏 高 低 多 少 相差 距 离'):
        if flags(t, '极值 最高 最低 最大 最小') and len(set(p.center for p in b.points)) == 1:
            diff = F(max(b.x) + min(b.x), 2) - F(b.points[0].center)
            if any(v == abs(diff) for _, v in literals(s)) and (
                ('高' in s and diff > 0) or ('低' in s and diff < 0)
            ):
                why = '原表极值均值与中心有符号差为' + str(diff) + '微米，不能用某个单点代替均值。'
    if (
        k == '实测'
        and flags(t, '均值 平均')
        and '比' in s
        and flags(s, '高 低 多 少 大 小')
        and not flags(s, '实测 读数 量得')
    ):
        why = '比较差量不等于原测量值。'
    if why:
        return dict(f, prior=f, field='基准复核', actual=why, verdict=OPEN)
    return f
