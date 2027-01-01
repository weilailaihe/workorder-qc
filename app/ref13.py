"""Bind ordinal groups, local offsets, change-of-basis and explicitly named subsets."""

from language12 import clean, count, Word, Clause, word_at
from frames13 import WORDS, Claim, Span
from decimal import Decimal

DICT = WORDS | {
    w: k
    for k, vs in {
        'high': '上界 上边界 上边 上线 上限 大端 顶端 上端 上沿',
        'low': '下界 下边界 下边 下线 下限 小端 底端 下端 下沿',
        'near': '相距 余量 离 距 距离 还差 只差 相隔 尚差 尚余 只剩 还剩 还余',
        'middle': '正中 中心 中点 中间数 中心值',
        'head': '头 前 前面 上面 先 开头 最前 起始',
        'tail': '尾 末 下面 最后 末尾 末端 后',
        'center': '中间 正中间',
        'follow': '接着 紧接 随后 接下来',
        'rest': '其余 剩余 剩下 另外',
        'touch': '压 碰到 触 到达 贴着 挨着 贴 顶到 压着 刚好在 触及 重合 恰在 等于',
        'inside': '限内 严格限内 开区间内 界内 区间内 公差里 里面 里头 范围内 范围里面',
        'sideUp': '上越限 向上越限 上超差',
        'sideDown': '下越限 向下越限 下超差',
        'beyond': '冲出去 越线 越限 超差 出界 越界 超限',
        'edge': '碰线 挨线 压线 碰边 触线 触限 界线 边线',
        'grow': '增加 加上 再大 增大 再高 提高',
        'shrink': '减少 减去 再小 降低 再低',
        'collective': '全表 所有 全部 各点 各处',
        'avg': '平均 均值',
        'tendency': '趋势 递增 递减 往上跑 往下跑',
        'repetitions': '遍 次 回',
        'sequential': '连量 连测 连续测量 重复测量',
        'samples': '样品 工件 产品 样件 零件',
        'factual': '实测 读数 实测值 数值',
        'collect': '都 均 一律',
        'side': '之外 以外 外头',
    }.items()
    for w in vs.split()
}
MAX = max(map(len, DICT))
ORD = ('个测点', '个测项', '测点', '处', '号点', '项', '格', '笔', '点', '行', '号')
DIGITS = '0123456789一二三四五六七八九十两'


def number(t, i):
    j = i
    while j < len(t) and t[j] in DIGITS:
        j += 1
    return count(t[i:j]) if j != i else None, j


def words(t):
    i = 0
    while i < len(t):
        j = i + 1 if t[i] == '第' else i
        v, end = number(t, j)
        unit = next((u for u in ORD if t.startswith(u, end)), '')
        if v and unit and not t.startswith(('机', '线'), end + len(unit)):
            end += len(unit)
            yield Word('id' if j > i or '号' in unit else 'count', t[i:end], i, end, v)
            i = end
            continue
        w = word_at(t, i, DICT, MAX)
        yield w
        i = w.end


def segments(line):
    text = clean(line)
    part = []
    sep = ''
    for w in words(text):
        if w.role in ('break', 'turn'):
            if part:
                yield Clause(text[part[0].pos : part[-1].end], tuple(part), None, sep)
            part = []
            sep = w.text
        else:
            part.append(w)
    if part:
        yield Clause(text[part[0].pos :], tuple(part), None, sep)


class Selector:
    def __init__(self, table):
        self.t = table
        self.rows = table.rows
        self.reset()

    def reset(self):
        self.domain = list(self.rows)
        self.focus = []
        self.used = []
        self.bound = None

    def select(self, c):
        r = c.roles
        ids = c.ids
        nums = c.words('count')
        if ids:
            if 'range' in r:
                return []
            if not set(ids) <= self.rows.keys():
                return []
            if '倒数' in c.text:
                return [self.domain[-i] for i in ids if i <= len(self.domain)]
            return ids
        quant = c.words('head', 'tail', 'center', 'follow', 'rest')
        if len(quant) == 1:
            w = quant[0]
            qty = next((v.value for v in nums if v.pos == w.end), None)
            if w.role == 'rest':
                left = [i for i in self.domain if i not in self.used]
                return left if qty is None or qty == len(left) else []
            if not qty and c.text[w.end - c.tokens[0].pos : w.end - c.tokens[0].pos + 1] in (
                '行',
                '项',
                '笔',
                '处',
                '格',
                '点',
            ):
                qty = 1
            if not qty or qty > len(self.domain):
                return []
            if w.role == 'follow':
                return [i for i in self.domain if i not in self.used][:qty]
            if w.role == 'head':
                return self.domain[:qty]
            if w.role == 'tail':
                return self.domain[-qty:]
            if w.role == 'center' and (len(self.domain) - qty) % 2 == 0:
                k = (len(self.domain) - qty) // 2
                return self.domain[k : k + qty]
        if 'collective' in r or len(nums) == 1 and nums[0].value == len(self.domain):
            return self.domain
        return self.focus if not nums else []

    def analyze(self, c, f):
        r = c.roles
        dims = c.words('size')
        vals = [v.value for v in dims]
        if r & {
            'question',
            'ask',
            'or',
            'hyp',
            'later',
            'approx',
            'intent',
            'unsupported',
            'approval',
            'release',
            'process',
            'retest',
            'blame',
            'pending',
            'cause',
            'condition',
        }:
            return
        if 'deny' in r or 'hold' in r:
            return
        if 'samples' in r:
            for w in c.words('samples'):
                j = w.pos - c.tokens[0].pos
                if j >= 2 and c.text[j - 1] == '件' and c.text[j - 2] in '23456789两二三四五六七八九':
                    f.test('样本范围', False, '各行是同一件的测点，不能作为多件抽样记录', True)
            return
        if 'sequential' in r and r & {'tendency', 'after', 'point', 'count', 'repetitions'}:
            f.test('时间序列', False, '不同测点没有重复测量或先后试验记录', True)
            return
        if r & {'joint', 'pair'} and not ('near' in r and 'pair' in r):
            return
        if (
            len(vals) == 1
            and 'count' in r
            and not r & {'low', 'high', 'touch', 'edge', 'inside', 'beyond'}
        ):
            same = [i for i, (_, _, x) in self.rows.items() if x == vals[0]]
            if len(same) == c.words('count')[0].value and len(same) > 1:
                self.domain = same
                self.used = []
                self.focus = same
                f.test('同读数组', True, '同读数逐行匹配', ids=same)
                return
        ids = self.select(c)
        if not ids:
            return
        explicit = bool(
            c.ids or r & {'count', 'head', 'tail', 'rest', 'center', 'follow', 'collective'}
        )
        if explicit:
            self.focus = ids
            self.used += ids
            self.bound = None
        if 'near' in r and r & {'high', 'low'} and not vals:
            self.bound = 'high' if 'high' in r else 'low'
        if self.bound and 'near' in r and vals and not explicit:
            r = r | {self.bound}
        if len(c.ids) > 1 or len(c.words('low', 'high')) > 1:
            return
        if c.unresolved:
            return
        if 'rest' in r and not self.used:
            return
        f.ids = tuple(ids)
        data = [self.rows[i] for i in ids]
        a, b, x = zip(*data)

        def check(label, ok, msg, active=False):
            f.test(label, ok, msg, active and explicit)

        if (
            'avg' in r
            and 'middle' in r
            and not vals
            and len(ids) == len(self.rows)
            and len(set(zip(a, b))) == 1
        ):
            check(
                '平均与中心',
                2 * sum(x) == len(x) * (a[0] + b[0]),
                f'合计 {sum(x)} μm，共 {len(ids)} 点，公差中心 {Decimal(a[0]+b[0])/2} μm',
            )
            return
        if 'middle' in r and not vals and not r & {'low', 'high', 'touch', 'edge', 'compare', 'rest'}:
            if '中间数' in c.text or '中心值' in c.text:
                check(
                    '中点检验',
                    all(2 * v == l + h for l, h, v in data),
                    '逐点比较两倍读数与上下限之和',
                    True,
                )
            return
        if r & {'sideUp', 'sideDown'}:
            return
        if not r & {'inside', 'edge', 'beyond', 'low', 'high', 'near'} and not (
            vals and c.ids and r & {'up', 'down'}
        ):
            return
        if (
            len(ids) == 1
            and len(vals) == 1
            and r & {'low', 'high'}
            and 'predicate' in r
            and c.ids
            and dims[0].pos < c.words('id')[0].pos
        ):
            expected = a[0] if 'low' in r else b[0]
            check('指定端点', vals[0] == expected, f'声明的端点值应为 {expected} μm', True)
            return
        if len(vals) > 1 and 'pair' not in r:
            return
        if r & {'grow', 'shrink'} and 'near' not in r:
            if len(vals) != 1 or len(ids) != 1 or not r & {'edge', 'touch'}:
                return
            future = x[0] + (vals[0] if 'grow' in r else -vals[0])
            targets = {a[0]} if 'low' in r else {b[0]} if 'high' in r else {a[0], b[0]}
            check('条件变动', future in targets, f'变动后 {future} μm，与端点比较', True)
            return
        if r & {'before', 'after', 'prior', 'compare'} and 'low' not in r and 'high' not in r:
            return
        if (
            r & {'near'}
            and vals
            and not r & {'factual', 'outcome', 'sideUp', 'sideDown', 'beyond', 'inside'}
        ):
            if not r & {'low', 'high'} or ('factual' in r and len(c.words('near')) > 1):
                return
            differences = [abs(v - (h if 'high' in r else l)) for l, h, v in data]
            if len(vals) == len(ids) and c.words('near')[0].pos < dims[0].pos:
                check('端点距离', differences == vals, f'距所指端点 {differences} μm', True)
            return
        if (
            vals
            and len(ids) == 1
            and r & {'up', 'down', 'beyond', 'sideUp', 'sideDown'}
            and len(c.words('up', 'down', 'beyond', 'sideUp', 'sideDown')) == 1
        ):
            op = c.words('up', 'down', 'beyond', 'sideUp', 'sideDown')[0]
            if (
                op.pos > dims[0].pos
                or op.text in ('大', '小', '高', '低', '偏大', '偏小')
                or r & {'gap', 'near'}
            ):
                return
            if r & {'low', 'high'}:
                d = x[0] - (a[0] if 'low' in r else b[0])
                if vals[0] in (a[0], b[0]):
                    return
            elif ids[0] in self.t.out:
                d = self.t.side[ids[0]] * self.t.margin(ids[0])
            else:
                return
            valid = abs(d) == vals[0] and ('up' not in r or d > 0) and ('down' not in r or d < 0)
            check('方向与偏差', valid, f'有符号偏差 {d} μm')
            return
        if vals:
            return
        if r & {'up', 'down', 'near', 'factual', 'gap', 'compare', 'eq', 'side', 'opposite'}:
            return
        if 'inside' in r and not r & {'low', 'high', 'edge', 'beyond'}:
            check(
                '范围状态',
                all(i in self.t.inside for i in ids),
                '逐点检查是否严格限内',
                bool(
                    r & {'head', 'tail', 'center', 'follow'}
                    and not r & {'rest', 'prior'}
                    and not c.ids
                ),
            )
        if r & {'edge', 'touch'} and not r & {'inside', 'beyond', 'sideUp', 'sideDown'}:
            if 'touch' in r and not r & {'low', 'high', 'edge'}:
                return
            valid = all(
                v == l if 'low' in r else v == h if 'high' in r else v in (l, h) for l, h, v in data
            )
            check(
                '端点状态',
                valid,
                '逐点核对是否落在所指端点',
                bool(r & {'head', 'tail', 'rest', 'center', 'follow'}),
            )
        if 'beyond' in r and not r & {'edge', 'low', 'high', 'inside'}:
            check('越限状态', all(i in self.t.out for i in ids), '逐点检查是否越限')

    def run(self, line):
        spans = []
        for c in segments(line):
            if c.separator not in ('', ','):
                self.reset()
            f = Span(c)
            spans.append(f)
            self.analyze(c, f)
        return spans
