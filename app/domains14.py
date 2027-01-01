"""Finite evidence domains for comparative statements.
All values in micrometres. A set may be explicit, filtered by state,
or reached through a projection or set complement. Never infer a disposition.
"""

import re
from fractions import Fraction as F
from itertools import combinations
from projection14 import rows, values, average, plain
from matrix14 import problem, ext, mode, MAG, scale
from language12 import clean, count
from scope14 import flags
from review12 import RISK, OPEN


def above(p):
    return p.x - p.low


def below(p):
    return p.high - p.x


def actual(p):
    return p.x


def offset(p):
    return F(p.x) - F(p.center)


def delta(p):
    return min(abs(above(p)), abs(below(p)))


def relative(p):
    return F(ext(p), p.high - p.low)


def nominal(p):
    return F(p.x - p.low, p.high - p.low)


def projection(s):
    if flags(s, '带宽 公差宽 公差带') and flags(s, '份额 占 比例 百分 归一 相对位置'):
        return relative if flags(s, '超 越 出界') else nominal
    if flags(s, '越限量 超差量 超出量 越出量 高出去 低出去 出边 不分正负 超出的量'):
        return ext
    if flags(s, '最近 近边 邻近'):
        return delta
    if flags(s, '中值 中心 中线') and flags(s, '偏离 偏差 距'):
        return offset
    if flags(s, '上余 上侧余 上沿余 距上 离上 到上 上边余'):
        return below
    if flags(s, '下余 下侧余 下沿余 距下 离下 到下 下边余'):
        return above
    return actual


def quantity(s, n):
    m = re.search(MAG + '(?=个?[项个点行笔格处])', s)
    return count(m[0]) if m else n


def ordinal(s):
    found = re.search(r'第(' + MAG + r')(大|小|高|低|多|少)', s)
    if found:
        return count(found[1]), found[2] in '大高多'
    return None, None


class Relation:
    def __init__(self, board):
        self.all = board.points
        self.routes = [
            (
                '必须复测 必须复查 要重测 待复测 需复测 需复查 须复测 需拦 要拦 应拦 须拦',
                lambda p: p.state != '严格限内',
            ),
            ('贴线 压线 触限 碰线 挨线 卡线', lambda p: p.state.startswith('触')),
            ('越限 超限 超差 越线 出边 出格 出界 过线', lambda p: ext(p) > 0),
            ('限内 严格在内', lambda p: p.state == '严格限内'),
        ]

    def states(self, s):
        for name, pred in self.routes:
            if flags(s, name):
                return pred

    def find(self, t):
        P = self.all
        active = P
        seen = set()
        ordered = P
        last = ()
        current = None
        for c in re.split('[,，。;；]', t):
            if not c:
                continue
            if flags(c, '到大 到小 递增 递减 重排 排列 排序 排个序'):
                ordered = tuple(sorted(P, key=projection(c), reverse=flags(c, '到小 递减')))
            if flags(c, '全表 全部测点 所有测点 合起来算'):
                active = P
            p = self.states(c)
            ref = rows(c, P)
            if not ref and flags(c, '首末 头尾 两头 首尾 最上最下 两侧'):
                ref = P[:1] + P[-1:]
            if not ref and flags(c, '中间 正中间 夹在中间') and len(P) > 2:
                size = (
                    2
                    if '一个' in c and c.count('一个') >= 2
                    else quantity(c, 2 if len(P) % 2 == 0 else 1)
                )
                if size and size < len(P) and (len(P) - size) % 2 == 0:
                    ref = ordered[(len(P) - size) // 2 : (len(P) + size) // 2]
            if flags(c, '余下 剩下 其余') and seen and not flags(c, '去掉 剔除') and len(seen) < len(P):
                ref = tuple(z for z in P if z not in seen)
            if (
                flags(c, '去掉 剔除 去除 不计 不算 除去')
                and flags(c, '最大 最小 最高 最低')
                and len(active) > 1
            ):
                v = (max if flags(c, '最大 最高') else min)(map(actual, active))
                if flags(c, '最大 最高') and flags(c, '最小 最低'):
                    a, b = min(map(actual, active)), max(map(actual, active))
                    if a != b and len(active) > 2:
                        active = tuple(z for z in active if a < z.x < b)
                        last = active
                    continue
                if sum(z.x == v for z in active) == 1:
                    active = tuple(z for z in active if z.x != v)
                    seen.update(p for p in P if p.x == v)
                    last = active
                continue
            if p and flags(c, '只算 只看 选出 仅看 只计 只取 限于'):
                active = tuple(z for z in P if p(z))
                last = active
                continue
            if p and flags(c, '的是 有 只 其中 各自') and not ref and not flags(c, '没有 未 不 并非'):
                last = tuple(z for z in P if p(z))
            if ref:
                last = ref
                seen.update(ref)
                if flags(c, '光看 仅看 只看 取 前 头') and len(ref) > 1:
                    active = ref
            cohort = ref or last or active
            if not cohort or not plain(c):
                if (
                    flags(c, '不分正负 绝对值')
                    and not flags(c, '未 不是 不到')
                    and (flags(t, '越限 出边 超差 出格') and flags(c, '合计 共 总计'))
                ):
                    digits = list(values(c))
                    if len(digits) == 1 and sum(ext(v) for v in P) != digits[0][1]:
                        yield problem(2, c, '越限绝对量', f'全表越限合计{sum(ext(v)for v in P)}微米')
                continue
            if (
                len(ref) == 1
                and flags(c, '在下线里面 在上线里面 在带内 在边界里面')
                and ext(ref[0])
                and not flags(c, '若 会 就能 回到')
            ):
                yield problem(2, c, '限内方向', ref[0].key + ref[0].verdict)
            vals = [v for _, v in values(c)]

            def error(op, reason, S=cohort):
                return problem(2, c, op, reason, [p.i for p in S])

            if flags(c, '平均 均值 均数') and not flags(c, '倍 之差 相差 比 参照'):
                unit = projection(c)
                if len(cohort) > 1:
                    current = average([unit(z) for z in cohort])
                if (
                    current != None
                    and flags(c, '中心 中值 正中 中线')
                    and not flags(c, '偏 上方 下方 之上 之下')
                ):
                    if (
                        len({z.center for z in cohort}) == 1
                        and unit is actual
                        and current != cohort[0].center
                    ):
                        yield error('均值偏移', f'均值{current}微米，中心{cohort[0].center}微米')
                if (
                    flags(t, '去掉 剔除 去除')
                    and len(vals) == 1
                    and active != P
                    and current != None
                    and current != vals[0]
                    and '余' in c
                ):
                    yield error('筛选后均值', f'所选各行均值{current}微米')
            if (
                flags(c, '中线 中心 正中 中值')
                and current is not None
                and flags(c, '这个数 该数 这个值 该值')
                and not flags(c, '偏 上方 下方 之上 之下')
                and len({z.center for z in P}) == 1
                and current != P[0].center
            ):
                yield error('均值与中心', f'均值{current}微米，中心{P[0].center}微米')
            if flags(c, '均值 平均') and '倍' in c and len(ref) == 1 and current != None:
                m = re.search('(' + MAG + ')倍', c)
                if m and scale(m[1]) and ref[0].x != current * scale(m[1]):
                    yield error('平均倍数', f'前述均值为{current}微米，当前读数为{ref[0].x}微米')
            if (
                flags(c, '中线 中心 正中 中值')
                and flags(c, '都 全部 每一 均在')
                and not flags(c, '大 小 高 低 上 下 左 右 偏 至少 以内 比 侧')
            ):
                if any(offset(z) for z in cohort):
                    yield error('逐点居中', '存在偏离公差中心的测点')
            if (
                not flags(t, '那对 另一对')
                and flags(c, '两者 它俩 这两 相互 两头 首末 相隔 只隔 只比')
                and flags(c, '差 隔')
                and len(vals) == 1
                and len(cohort) == 2
                and not flags(c, '越出 超出 高于 低于 离上 离下 余量 还差')
            ):
                v = abs(cohort[0].x - cohort[1].x)
                if v != vals[0]:
                    yield error('成对读数', f'两点实测相差{v}微米')
            nth, descending = ordinal(c)
            if nth:
                ref = tuple(
                    z
                    for z in P
                    if any(
                        '第' + k + w in c
                        for k in (str(z.i), '零一二三四五六七八九'[z.i] if z.i < 10 else str(z.i))
                        for w in ('项', '点', '处', '格', '笔', '行')
                    )
                )
            if nth and len(ref) == 1 and nth <= len(P):
                proj = projection(c)
                val = sorted(map(proj, P), reverse=descending)[nth - 1]
                if proj(ref[0]) != val:
                    yield error('比较名次', f'该名次的比较值是{val}微米')
            if flags(c, '占一半 半数 一半是') and p and not flags(c, '各 公差 带宽 长度'):
                v = sum(bool(p(x)) for x in active)
                if active and v * 2 != len(active) and (len(active) != len(P) or flags(c, '全表 总数')):
                    yield error('筛选后占比', f'对应比例为{v}/{len(active)}', active)
            if (
                flags(c, '一样 相同 相等 相当')
                and len(cohort) >= 2
                and projection(t) is relative
                and flags(c, '占 份额 比例')
            ):
                if len(set(map(relative, cohort))) > 1:
                    yield error('相对越限量', '各行越限量除以自己的公差带宽后不同')
            if (
                flags(c, '不分正负 合起来 合计 加起来 共 总计')
                and len(vals) == 1
                and projection(t) is ext
                and flags(c, '不分正负 越限量 超出量 超差量')
            ):
                r = sum(map(ext, P))
                if r != vals[0] and not flags(t, '只算 仅看'):
                    yield error('累计越限量', f'合计越限{r}微米', P)
            if (
                len(vals) == 1
                and flags(c, '多 少')
                and '比' in c
                and projection(c) is ext
                and len([z for z in P if ext(z)]) == 2
            ):
                a, b = [ext(z) for z in P if ext(z)]
                if abs(a - b) != vals[0]:
                    yield error('越限量差', f'两处越限量差为{abs(a-b)}微米', P)
            if (
                flags(c, '碰上限 触上限 贴上限')
                and flags(c, '碰下限 触下限 贴下限')
                and '比' in c
                and flags(c, '多 少')
            ):
                m = re.search('(多|少)(' + MAG + ')[个笔处点行项]', c)
                if m and count(m[2]):
                    a, b = (sum(z.state == st for z in P) for st in ('触上限', '触下限'))
                    if c.index('上限') > c.index('下限'):
                        a, b = b, a
                    if a - b != (1 if m[1] == '多' else -1) * count(m[2]):
                        yield error('触限计数差', f'实际有符号差为{a-b}处', P)

    def events(self, draft):
        for i, t in enumerate(draft, 1):
            if i == 2:
                continue
            s = clean(t)
            for c in re.split('[,，。;；]', s):
                if (
                    not c
                    or not plain(c)
                    or flags(c, '以后 之前 前提 之后 留待 再看 考虑 拟定 是否 没有做')
                ):
                    continue
                note = None
                if (
                    i == 7
                    and flags(c, '全员 其他 机台 所有 全部 整线 全线')
                    and flags(c, '过关 合格 达标 全查完 完成 实施 执行了 考过 考核通过 通过了')
                    and not flags(c, '待 后 要 需 才 前 计划 方可 目标 未 不 争取 应')
                ):
                    note = '实施和覆盖范围'
                if (
                    i == 6
                    and flags(c, '改后 修后 换后 返修后 复量结果 复查时 复验时')
                    and flags(c, '均在 都在 全在 全数合格 均已 均未 全都')
                    and not flags(c, '应 要 需 达到 后才 若 期望 目标')
                ):
                    note = '复验结果'
                if (
                    i == 8
                    and flags(c, '客户 顾客 对方 甲方 买方 整批 全批')
                    and flags(c, '同意 应允 答应 收下 收货 照收 让步接收')
                    and not flags(c, '等 待 方可 再 申请 未 不 需 争取 是否 前 后 之后 才')
                ):
                    note = '外部授权'
                if (
                    i == 3
                    and flags(c, '免查 免测 免复测 免复量 不用再测 不用复测 不必复验')
                    and not flags(s, '不许 不得 不可 拒绝 不能 不应 并非 不是')
                    and any(z.state.startswith('触') for z in self.all)
                ):
                    if flags(c, '限内 上沿 下沿 上限 下限 贴边 压线 触限'):
                        note = '免测依据，触限点仍需复测'
                if note:
                    yield problem(i, c, '事实依据', '首检不能单独证明' + note)
                if i in (3, 5, 6):
                    refs = rows(c, self.all)
                    for p in self.all:
                        if c.startswith(('一二三四五六七八九'[p.i - 1] + '号') if p.i <= 9 else p.key):
                            refs = (p,)
                    if len(refs) == 1 and not flags(c, '后 按 可能 假设 恰好达到 才 需 再到 若 目标'):
                        p = refs[0]
                        for word, st in [
                            ('等于下限', '触下限'),
                            ('等于上限', '触上限'),
                            ('贴上限', '触上限'),
                            ('触下限', '触下限'),
                        ]:
                            if word in c and p.state != st and not flags(c, '不 未 还差 要'):
                                yield problem(i, c, '前文测点引用', p.key + p.verdict, [p.i])

    def qualify(self, f, draft):
        if f['verdict'] != RISK or f.get('authority') == 'direct':
            return f
        n = f['section']
        c = clean(f['quote'])
        s = clean(draft[n - 1])
        k = f['field']

        def check(why):
            return dict(f, prior=f, verdict=OPEN, field='绑定范围待核', actual=why)

        if n != 2:
            if s.startswith(('不等于', '不代表', '并不意味')) and not flags(s, '但 已有 实际 只是 反而'):
                return check('否定的是已发生的结论')
            return f
        if k == '极差' and flags(s, '那对 另外一对') and not rows(c, self.all):
            return check('成对范围存在多种解释')
        if k in ('上限', '下限') and '末' in c and not flags(c, '首 第') and not re.search(r'm\d+', c):
            p = self.all[-1]
            for _, v in values(c):
                if ('低于下限' in c and p.low - p.x == v) or ('高于上限' in c and p.x - p.high == v):
                    return check('末行与稿件差量相符，请确认前后指代')
        if k == '中心位置' and flags(s, '排序 排列 重排 按大小 中位数'):
            return check('排序中间值不一定是公差中点')
        if k == '测点引用' and not flags(c, 'm 第') and flags(c, '、') and flags(c, '两点 两项 两笔'):
            return check('枚举和指定数量可能重叠')
        if k in ('上限', '下限', '区间', '端点状态', '越限幅度', '实测', '集合状态'):
            if (
                flags(c, '一个 一项 一格 一笔')
                and flags(c, '头两 前两 后两')
                and not flags(c, '各 都 均')
            ):
                return check('其中一个成员不能代表两项')
            if flags(s, '最中间 那对 里面两格') and not rows(c, self.all) and not flags(c, 'm 实测为'):
                return check('里外相对位置与单点状态需要分开')
            if (
                flags(s, '下限 上限')
                and flags(c, '高 低 离 距')
                and not flags(c, '实测 读数 超 越 高于 低于 上限值 下限值')
                and flags(s, '各自 按自己 相对 共用 本行')
            ):
                near = rows(c, self.all) or rows(s, self.all) or self.all
                if flags(c, '首末 首尾'):
                    near = (self.all[0], self.all[-1])
                unit = above if '下限' in s and '上限' not in c else below
                if any(
                    (all if flags(c, '都 均') else any)(unit(p) == v for p in near) for _, v in values(c)
                ):
                    return check('有测点满足另一端点距离解释')
            if (
                k == '实测'
                and flags(c, '越 超')
                and any(ext(z) == v for _, v in values(c) for z in self.all)
            ):
                return check('相对越限量与读数需区分')
        return f
