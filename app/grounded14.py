"""Ground relative measurements against explicit selector scopes and exact features.
Only the matching assertion is eligible for rebinding, never its neighbours.
"""

from fractions import Fraction as F
from dataclasses import dataclass
from collections import defaultdict
from language12 import clean, count
from scope14 import flags, ORD, positions
from certificates14 import proof
from review12 import RISK, OPEN
from typed14 import Witness, inspect, quantities, select, profile, avg, eligible, simple_number, single
from matrix14 import MAG
import re


def endpoint(t):
    low = flags(t, '下边 下沿 下限 下端点 小端 下界 下杠 底线')
    high = flags(t, '上边 上沿 上限 上端点 大端 上界 上杠 顶线')
    if low == high:
        return
    return '上限' if high else '下限'


def ordinal(t, P):
    matches = list(ORD.finditer(t))
    if len(matches) != 1:
        return
    k = positions(matches[0], len(P))
    if k and 1 <= k <= len(P):
        return P[k - 1]


def nextpoint(c, prior, P):
    if not prior:
        return
    if re.match(
        r'^(?:再|接着)?(?:往下|向后|下|再下|往后|后面)(?:一|第1|第一|那)?(?:个)?(?:测点|项|笔|个数|读数|行|处|格)',
        c,
    ):
        if prior.i < len(P):
            return P[prior.i]
    if re.match(
        r'^(?:再|接着)?(?:往上|上|往前|向前)(?:一|那)?(?:个)?(?:测点|项|笔|个数|读数|行|处|格)', c
    ):
        if prior.i > 1:
            return P[prior.i - 2]


def restricted(s):
    return not eligible(s) or flags(
        s,
        '那个 哪个 模糊 打算 每对 两端 前一 另一 先后 各自都 旁边 之后 以后 计划 录错 写成 可能 此前 原来 未达 至少 内外 公差带外 允许误差 分别 第一个比 假使 如若 最大的 最小的 实测差 允许值 为准达 重新调整 同一处 调大 假定 是否 之一 大于等于 小于等于 完成后',
    )


def relative(P, s):
    if restricted(s) or flags(
        s,
        '分组 第一对 每组 组内 按大小 排序 由高到低 由低到高 从小 从大 降序 升序 重排 反过来 最大值 最小值',
    ):
        return
    prior = None
    for c in s.split(','):
        if not c:
            continue
        if flags(c, '其余 其他 余下 两点 三个 这组 再有 之后'):
            prior = None
            continue
        p = ordinal(c, P)
        if not p:
            p = nextpoint(c, prior, P)
        if (
            not p
            and not list(ORD.finditer(c))
            and c.startswith(('比', '距', '离', '高于', '低于', '超上', '高出', '少于', '低过', '超出'))
        ):
            p = prior
        prior = p
        if not p or flags(
            c,
            '与 和 相对 相互 其余 两点 另一个 第二次 这个值 那个 倒数前 排第 最高 最低 差不多 各 都 两个 余下 其他 另 两处 下一组',
        ):
            continue
        end = endpoint(c)
        num = simple_number(c)
        if not end or not num:
            continue
        a, b, y = num
        if c[b:].strip('整.了') or flags(
            c[:a],
            '微米 毫米 厘米 丝 允许 误差 变化 增长 减去 仍差 极差 余量差 组 先后 每 近似 偏差值 到底 上限值为 下限值为',
        ):
            continue
        if len(list(ORD.finditer(c))) > 1:
            continue
        anchor = p.high if end == '上限' else p.low
        head = c[:a]
        marker = re.search(
            r'(?:距|距离|离)(?:自身|自己|本行|该行|本处|本档|本项|其|的)*?(?:上边|下边|上限|下限|上端点|下端点|上沿|下沿|上杠|下杠|上界|下界|大端|小端)(?:相差|相距|的距离为|为|还有|尚有|还差|仅|只差)?$',
            head,
        )
        if marker and not flags(head, '减去 超出 偏离 差值 绝对值之差'):
            yield Witness(c, '实测与' + end + '的绝对距离', (p,), y, F(abs(p.x - anchor)))
            continue
        op = re.search(
            r'比(?:自身|自己|本行|该行|本处|本档|本项|其|的)*?(?:上边|下边|上限|下限|上端点|下端点|上沿|下沿|上杠|下杠|上界|下界|大端|小端)(?:又|还|仅|只|略)*([多少高低大小])(?:了|出)?$',
            head,
        )
        if op and not flags(head, '偏离 差值 限内 距 离 倍 余量 到边'):
            sign = 1 if op[1] in '多高大' else -1
            yield Witness(
                c, ('实测减' + end if sign > 0 else end + '减实测'), (p,), y, F(sign * (p.x - anchor))
            )


def bygroups(P, s):
    if (
        len(P) < 3
        or restricted(s.replace('实测减', '净差').replace('减去', '减'))
        or not flags(s, '奇数 偶数 单号 双号')
    ):
        return
    if not flags(s, '行号 表序 行序 奇数行 偶数行 单号 双号') or flags(
        s, '重新排序 去掉 剔除 前几 排序 读数为奇 第 只取 除外 之中 极值 其中 各一 半数'
    ):
        return
    checks = []
    for k, v in [
        ('下端差', '减本行下限 减去下限 减下限 减去各自下限 减本项下限'),
        ('上端差', '上限减实测 上限减去实测 上限减本行实测'),
        ('距中心', '偏离中心的绝对值 偏离中点的绝对值'),
        ('实测', '实测均值 实测平均 平均读数 平均实测值'),
    ]:
        if flags(s, v):
            checks.append(k)
    if len(checks) != 1 or not flags(s, '平均 均值'):
        return
    kind = checks[0]
    nums = profile(P)[kind]
    delta = avg(nums[1::2]) - avg(nums[::2])
    for c in s.split(','):
        number = simple_number(c)
        if not number:
            continue
        a, b, y = number
        m = re.fullmatch(
            r'(奇数|偶数|单号|双号)(?:行|组|的平均值|的均值)*比(奇数|偶数|单号|双号)(?:行|组|的平均值|的均值)*([高低多少大小])(?:了|出)?',
            c[:a],
        )
        if not m or c[b:].strip('整.'):
            continue
        if (m[1] in ('偶数', '双号')) == (m[2] in ('偶数', '双号')):
            continue
        sign = (1 if m[1] in ('偶数', '双号') else -1) * (1 if m[3] in '高多大' else -1)
        yield Witness(
            c, kind + '分组均值' + ('偶数减奇数' if sign == 1 else '奇数减偶数'), P, y, sign * delta
        )


def rank(P, text):
    prior = None
    for line in re.split('[。;,]', text):
        if not line:
            continue
        if restricted(line) or flags(
            line,
            '并列 同样近 不止 重排 每组 余下 里面的 其中 后两 前两 最后两 之一 和 与 相比 比较 依次 稳定 很接近 几乎',
        ):
            prior = None
            continue
        p = ordinal(line, P)
        if (
            not p
            and flags(line, '它 该点 这一点 这一处 该项 此点 此项')
            and not list(ORD.finditer(line))
        ):
            p = prior
        prior = p
        if p and flags(line, '最靠近 最接近 最近') and endpoint(line):
            end = endpoint(line)
            if not re.search(
                r'最(?:靠近|接近)(?:本行|自身|自己|本项|的)*(?:上限|下限|上沿|下沿|上界|下界)$', line
            ):
                continue
            if not flags(line, '所有 在全表 全表 之中 全部 表里 表内 各行') and not re.search(
                r'^m0*\d+(?:是|的)?(?:实测值|读数)?最', line
            ):
                continue
            m = re.search('(' + MAG + ')(?:处|项|格|点|行|笔)之中', line)
            if m and count(m[1]) != len(P):
                continue
            distances = [abs((q.high if end == '上限' else q.low) - q.x) for q in P]
            if distances.count(min(distances)) != 1:
                continue
            yield Witness(
                line,
                '距' + end + '最近点的原表行号',
                P,
                F(p.i),
                F(distances.index(min(distances)) + 1),
                '号',
            )


def derived(b, text):
    if len(b.points) > 8:
        return
    text = clean(text)
    for s in re.split('[。;!?\\n]', text):
        if s:
            yield from relative(b.points, s)
            yield from bygroups(b.points, s)
    yield from rank(b.points, text)
    yield from explicit(b, text)


def apply(b, draft, facts):
    index = defaultdict(list)
    more = list(derived(b, draft[1]))
    for w in more:
        index[w.phrase].append(w)
    for x in facts:
        if (
            x['section'] != 2
            or x.get('authority') in ('direct', 'certificate')
            or x['verdict'] not in (OPEN, RISK)
        ):
            yield x
            continue
        keys = index.get(clean(x['quote']).strip('。;,.'), [])
        if len(keys) != 1 or not keys[0].matches():
            yield x
            continue
        w = keys[0]
        if (w.unit == '号' and x['field'] == '定性阈值') or (
            w.unit == '微米'
            and x['field']
            in (
                '语义歧义',
                '测点与范围',
                '候选关系待核',
                '下限',
                '上限',
                '证据绑定待核',
                '端点差值',
                '实测',
                '基准待确认',
            )
        ):
            yield dict(
                x,
                prior=x,
                verdict='相符',
                authority='rebound',
                field='关系与范围复算',
                scope=[p.i for p in w.points],
                actual=w.explain(),
            )
        else:
            yield x
    previous = set()
    for w in more:
        if w.matches() or w.phrase in previous:
            continue
        previous.add(w.phrase)
        yield proof(2, w.phrase, '定位后复算', w.explain(), w.points)


# Explicit claim syntax is bound by original order even when another row has
# exactly this value. No nearest-value search or fuzzy row matching.
def explicit(b, text):
    text = clean(text)
    for sentence in re.split(r'[。;\n]', text):
        if flags(
            sentence,
            '如果 可能 若 设想 例如 例子 目标 建议 复测后 复量后 假设 预测 预计 误写 写错 抄错 不得 不要 请勿 “ ” 引用 排序 降序 升序 由大到小 由小到大 重新排 重新编号 另表 修改为 返修后 计划 是否 有没有 据称 声称 不是 待确认 原先 应为 之前 复测值 待核 先假定 按大小 第一次 第二次 ? 英寸 厘米 微米 μm 丝 cm 余量 差值 公差表',
        ):
            continue
        for block in re.split(r'[,：:]', sentence):
            m = ORD.match(block)
            if not m:
                continue
            i = positions(m, len(b.points))
            if not i or not 1 <= i <= len(b.points):
                continue
            if m['relative'] or block.startswith('倒数'):
                continue
            tail = block[m.end() :]
            if m['m'] and tail and tail[0].isdigit():
                continue
            k = re.fullmatch(
                r'\s*(?:(?:的)?(?:实测值|实测|读数|测得|量得|实际测值|测量值)(?:为|是)?|=)?(\d{1,6}\.\d{3})(?:毫米|mm)?(?:为|判为|属|属于|恰好|正好|刚好|正|已|在)?(?:严格限内|在限内|限内|带内|超上限|超下限|触上限|触下限|等于上限|等于下限|触限|越限|超限|高于上限|低于下限|合格|不合格|压上限|压下限|贴上限|贴下限|出界|到上限|到下限|到上边|到下边)?(?:\d{1,4}\.\d{1,3}(?:毫米|mm)?)?',
                tail,
            )
            if not k:
                continue
            # A bare long decimal must not be split into a reading and a delta.
            if re.search(r'\.\d{4}', tail) or re.search(r'\d[.]\d+[.]\d', tail):
                continue
            p = b.points[i - 1]
            yield Witness(block, '原行实测', (p,), F(k[1]) * 1000, F(p.x))
