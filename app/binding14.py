"""Scope consistency across clauses, distinct from free-form role classification."""

from fractions import Fraction as F
import re
from language12 import clean, count
from matrix14 import MAG, ext
from review12 import RISK, OPEN
from scope14 import flags, ORD, positions
from certificates14 import proof
import typed14 as t


def nonrelease(s):
    moves = '放行 转序 出库 结案 发运 发货 销单 让步 装车 交货 入库 交付 关闭'.split()
    for clause in re.split('[,。;]', s):
        for m in re.finditer('|'.join(moves), clause):
            prefix = clause[: m.start()]
            if not re.search(
                r'(?:不要|不许|暂不|不得|禁止|不能|不准|不予|不让|不作|不可|不许直接|暂缓|暂停|未予|不能直接|先别|别|勿|未|不)(?:擅自|直接|先)?$',
                prefix,
            ):
                return False
    return flags(s, ' '.join(moves)) and not flags(
        s,
        '批准 完成 已 了 签字 经办 通过 验收 豁免 免复测 免检 放过 批次 整批 客户 交接完 仍然 照旧 可先 已经 后照 先走 让过 申请过',
    )


def compare_groups(P, s):
    if not t.eligible(
        s.replace('复测', '核验').replace('复量', '核验').replace('重测', '核验')
    ) or flags(s, '重排 从小 从大 排序 比例 顺序反过来 换序 差不多 以前 之前 事后 合起来 同一组 已经 免复测'):
        return
    pair = re.search(
        r'(前|头)(' + MAG + r')' + t.QWORD + r'[、与和,及或跟]*(?:后|末)(' + MAG + r')' + t.QWORD, s
    )
    if pair and count(pair[2]) and count(pair[3]) and count(pair[2]) + count(pair[3]) == len(P):
        k = count(pair[2])
    elif len(P) % 2 == 0 and flags(s, '前半 后半 上半 下半 两半 各半'):
        k = len(P) // 2
    else:
        return
    if flags(s, '复测 复量 重测 重量 再测 再量 重看 复看 复检 复验 重验 复查 重查 隔离 复核') and flags(
        s, '须 需 得 要 应 必 按规 该'
    ):
        label = '需复测'
        fn = lambda p: p.state != '严格限内'
        if flags(s, '越限 触限 检具 已测 只复 超限 超差'):
            return
    elif flags(s, '越限 超差 超限 出界') and not flags(s, '触限 在内 限内'):
        label = '越限'
        fn = lambda p: bool(ext(p))
    elif flags(s, '触限 压线 贴线') and not flags(s, '越限 超差 超限 限内'):
        label = '触限'
        fn = lambda p: p.state.startswith('触')
    else:
        return
    a, b = sum(map(fn, P[:k])), sum(map(fn, P[k:]))
    pred = None
    comp = re.search(
        r'([前后上下])(?:一|面|边|半|那|组|段|拨|边的|截|部分|组的)*比([前后上下])(?:一|面|边|半|那|组|段|拨|截|部分|的)*(多|少)了?('
        + MAG
        + r')(?:个|项|处|点|行|笔|格)',
        s,
    )
    if comp and (comp[1] in '前上') != (comp[2] in '前上') and count(comp[4]) is not None:
        pred = count(comp[4]) * (1 if comp[3] == '多' else -1) * (1 if comp[1] in '前上' else -1)
    if pred is not None and a - b != pred:
        yield proof(
            2,
            s,
            '分组有向计数',
            f'按表序切分，前{k}项{label}{a}处，其余{b}处。前组减后组为{a-b}处，原句为{pred}处。',
            P,
        )


def group_state(P, text):
    for s in re.split('[。;!?]', text):
        yield from compare_groups(P, s)
        if not t.eligible(s) or flags(
            s,
            '规定为 假定 对照 作为 如果是 后来 已修 需要验证 复量 复测 变更 说法 抄错 比例 允许 样件 原先 计划',
        ):
            continue
        domain = ()
        for c in s.split(','):
            chosen = t.select(c, P)
            if chosen:
                domain = chosen
            elif flags(
                c,
                '余下 其他 别的 剩下 再看 下一 另一 其他的 除此 另外 其余 中间一 其中 还有 的点 外面 一点 末项 首项',
            ):
                domain = ()
            if len(domain) < 2:
                continue
            if flags(
                c,
                '并非 不是 不全 可能 几乎 不在 不算 不都 都不 没 假如 条件 算作 只有 重新 如果 偏差 允许值 里边的 距 余量 之差 平均 均值 之和 最大 最小 间距 另外 各自到',
            ):
                continue
            if re.search(
                r'(?:全|全都|一律|都|均)(?:落|处|归|算|是|属|属于|位于|在|为|是严格|在严格|严格在|落在)?(?:限内|带内|严格限内|开区间内)(?:了|的)?$',
                c,
            ):
                outside = [p for p in domain if p.state != '严格限内']
                if outside:
                    yield proof(
                        2,
                        s,
                        '分组全称判断',
                        '原表所指组中'
                        + '、'.join(p.key + p.state for p in outside)
                        + '，不满足全组严格限内',
                        domain,
                    )
            if not chosen:
                domain = ()


def exclusion(P, draft):
    for n in (3, 6):
        for s in re.split('[。;!?]', clean(draft[n - 1])):
            if flags(
                s,
                '不能 可否 何时 能否 能不能 不准 不得 不应 不可以 不能说 禁止 并非 不是 不允许 不可 别 不许 免测不行 不赞成 调查 是否 有人说 之前 误写 可能 若 假设 如果 应查 清单上 没有依据 不能免 不再漏 不可漏 还需确认 不代表 不等于 拒绝 不同意 不支持 这样不对 说法 纠正 “ 误以为',
            ):
                continue
            domain = ()
            for c in s.split(','):
                chosen = t.select(c, P)
                if chosen:
                    domain = chosen
                elif flags(
                    c,
                    '其余 其他 剩余 另一 剩下 另外 末处 再看 以后 明天 后续 第 只量 别的 正常点 限内的',
                ):
                    domain = ()
                if (
                    domain
                    and flags(
                        c,
                        '不复测 不测了 不用量 免重测 免复测 免查 不重测 免去复量 不再复量 免检 免测 不必再量 不必再测 不再测 不用再查 不测 不需再量 不必复查 免复量 免验 免重查 不用复量 跳过复测 无需复测 不再重测',
                    )
                    and not flags(
                        c,
                        '不测不 不测怎么 不测就 不测会 不测算 不测还 不测不能 不测完 不测量具 不测别的 不测其他 不测其余 不测限内 不测同批 不测温 不测粗糙度 不测试 不测光 不测力 决不能 绝不能 不是不 不测不行 因为还没 再不测 未决定 不测的话 限内无需 不测其余 还没决定',
                    )
                ):
                    violating = [p for p in domain if p.state != '严格限内']
                    if violating:
                        yield proof(
                            n,
                            s,
                            '复测对象豁免',
                            '、'.join(p.key + p.state for p in violating) + '，不得豁免隔离复测。',
                            domain,
                        )
                if not chosen:
                    domain = ()


def reconcile(b, draft, facts):
    text = clean(draft[1])
    P = b.points
    ws = [*t.inspect(b, text), *t.quantities(b, text)]
    matching = {w.phrase: w for w in ws if w.matches()}
    for f in facts:
        why = ''
        if f['verdict'] == RISK and f.get('authority') not in ('certificate', 'direct'):
            w = matching.get(clean(f['quote']).strip('。;,.'))
            if (
                f['section'] == 2
                and w
                and f['field']
                in ('下限', '上限', '均值', '实测', '偏差', '带宽', '实测差', '实测均值', '极差', '中心')
                and len(w.points) == 1
            ):
                if w.kind in (
                    '实测减上限',
                    '实测减下限',
                    '上限减实测',
                    '下限减实测',
                    '实测与上限的绝对距离',
                    '实测与下限的绝对距离',
                ):
                    why = w.explain()
            if (
                f['section'] in (3, 8)
                and f['field'] in ('证据范围', '放行')
                and nonrelease(clean(draft[f['section'] - 1]))
            ):
                why = '禁止或暂缓流转不构成授权。'
        if why:
            yield dict(
                f, verdict='语义已识别', field='范围再核', actual=why, prior=f, authority='rebound'
            )
        else:
            yield f
    for w in ws:
        if not w.matches():
            yield proof(2, w.phrase, '关系式复算', w.explain(), w.points)
    yield from group_state(P, text)
    yield from exclusion(P, draft)


def assignment(s):
    """A bounded single-clause work allocation, not a past-tense assertion."""
    t = clean(s).strip('。;')
    if not 3 <= len(t) <= 52 or re.search(r'[,;。:!?、…\d"“”]', t):
        return False
    if flags(
        t,
        '了 已 昨 今 前 后来 刚 亲自 实际 过 到场 到齐 到位 收到 签 妥 负责了 完 报过 在场 参加 会过 会议 认领 属实 定案 按时 确认 认定 客户 发来 以前 此前 方才 早 见证 结果 反馈 十点 发出 返还 通过 证明 负责过 录入 归档 审批 结案 放行 传回 回执 上交 追责 是他 是由 并 但 后已 刚才 来自 免 记录在',
    ):
        return False
    if not (
        t.startswith(('请', '拟请', '安排', '建议', '让'))
        or re.fullmatch(r'[^由]{0,14}由[^由]{2,28}', t)
    ):
        return False
    if not flags(
        t, '员 岗 班 组 工 师 检 技术 质保 质量 品管 测量 生产 值班 装调 车间 巡检 现场 计量 领班 主任'
    ):
        return False
    return t.endswith(
        tuple(
            '复算 复核 核对 对表 核实 查对 校对 共查 排查 会同复核 接手 交检 对照 跟进 查证 登记 牵头 负责 记录 量测 复量 复查 复检 协查 检查 复核尺寸 复审'.split()
        )
    )
