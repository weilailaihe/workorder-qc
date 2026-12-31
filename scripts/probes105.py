"""Development contrast cases. No access to the question bank."""

from decimal import Decimal
from random import Random


def examples(seed=3073, repeats=10):
    rng = Random(seed)
    names = ['M{:02}', '第{}个测点', '{}号点', '第{}行', '第{}处', '第{}测点']

    def mm(x):
        return f'{x//1000}.{x%1000:03d}'

    for k in range(repeats):
        n = 5 + k % 2
        base = rng.randrange(1500, 75100)
        span = rng.randrange(31, 75)
        u = base + span
        v = rng.randrange(2, span // 2)
        hi, lo = rng.sample(range(1, 15), 2)
        # Both endpoints, strict interior, and both sides of a violation.
        x = [base, u, base + v, u + hi, base - lo] + ([u - v] if n == 6 else [])
        perm = rng.sample(range(n), n)
        rows = [[mm(base), mm(u), mm(x[i])] for i in perm]
        p, q, r, s, t = [names[(i + k) % len(names)].format(1 + perm.index(i)) for i in range(5)]

        def val(i):
            unit, factor = [('微米', 1), ('mm', 1000), ('μm', 1), ('厘米', 10000), ('毫米', 1000)][
                k % 5
            ]
            return format(Decimal(i) / factor, 'f') + unit

        def pair(tag, frame, good, bad):
            return tag, rows, 2, frame.format(good), frame.format(bad)

        yield pair(
            '顺序与归属',
            f'{q}、{p}一个压上限，一个压下限。{{}}',
            f'前者读数{mm(u)}毫米',
            f'前者读数{mm(base)}毫米',
        )
        yield pair('否定', p + '正好落在下限上，{}。', '不能归入严格限内', '可以归入严格限内')
        yield pair('严格关系', q + '没有超过上限，{}。', '也没有低于上限', '却低于上限')
        yield pair('偏差', s + '往上超出{}。', val(hi), val(hi + 1))
        yield pair('相对', t + '在下限以下{}。', val(lo), val(lo + 1))
        yield pair('单位', t + '还得增加{}才能碰到下限。', val(lo), val(lo + 1))
        yield pair('余量', r + '往下还有{}的余地。', val(v), val(v + 1))
        yield pair('方向', r + '距离下限比距离上限更{}。', '近', '远')
        yield pair('测点排序', r + '到下限的距离比' + p + '{}。', '大', '小')
        yield pair('最大最小', '全表读数最高的是{}。', s, r)
        yield pair(
            '极差', '最大读数与最小读数之差为{}。', val(span + hi + lo), val(span + hi + lo + 1)
        )
        yield pair('总数', f'首件壳体共测{n}处，其中有{{}}处超出公差范围。', 2, 1)
        yield pair('子集', s + '、' + t + '及' + p + '中有{}处越限。', 2, 3)
        yield pair('补集', '除了' + s + '、' + t + '之外，其余测点{}。', '都没有越限', '都严格限内')
        yield pair('分类计数', f'触限2处，越限2处，其余{{}}处位于限内。', n - 4, n - 3)
        yield pair('仅有', f'仅{{}}两个点触限。', p + '和' + q, p + '和' + r)
        yield pair('顺序', s + '与' + q + '分别为越限和{}。', '触限', '限内')
        yield pair(
            '双差值',
            s + '和' + t + '分别高于上限' + val(hi) + '、低于下限{}。',
            val(lo),
            val(lo + 1),
        )
        yield pair('限带', '本表公差带宽为{}。', val(span), val(span + 1))
        yield pair(
            '两点差值',
            t + '的读数较' + s + '的读数小了{}。',
            val(span + hi + lo),
            val(span + hi + lo - 1),
        )
        yield pair('超差最值', '全表最大越限量为{}。', val(max(lo, hi)), val(min(lo, hi)))
        yield pair('比例', '全表{}个点中有2个触限。', n, n + 1)
        yield pair(
            '指代',
            f'{s}实测{mm(u+hi)}毫米，{r}实测{mm(base+v)}毫米。' + '{}高于上限。',
            '前者',
            '后者',
        )
        yield pair(
            '整表顺序',
            '按原表顺序读数依次为{}毫米。',
            '、'.join(a[2] for a in rows),
            '、'.join(a[2] for a in rows[::-1]),
        )
        yield pair('计数与并列', f'本次检查{n}个点，越上限、低于下限的各有{{}}处。', 1, 2)
        yield pair('并列', s + '和' + t + '都在公差带之外，{}。', '一个偏大一个偏小', '都偏大')
        yield pair('绝对值', r + '距上限和下限依次为{}微米。', f'{span-v}、{v}', f'{v}、{span-v}')
        yield pair('减法', f'{t}实测值减去下限，结果为{{}}。', '-' + val(lo), '+' + val(lo))
        yield pair('量词', '至少有{}个测点触限。', 2, 3)
        yield pair('量词', '严格限内的测点不超过{}个。', n - 4, n - 5)
        yield pair('阈值', s + '的超差量{}' + val(hi) + '。', '不超过', '小于')
        yield pair('包含', r + '的读数介于' + mm(base) + '与{}毫米之间。', mm(u), mm(base + v - 1))
        yield pair('省略单位', f'{q}的读数是{mm(u)}，换算成微米为{{}}。', u, u + 1)
        yield pair('反事实', s + '如果减少' + val(hi) + '，则{}。', '刚好触及上限', '严格限内')
        yield pair('口语', q + '卡着上限，{}。', '没超出去', '已经超出去')
        yield pair('方向与单位', s + '比允许的最大值多{}。', val(hi), val(hi + 1))
        yield pair('等式', r + '加上{}正好等于上限。', val(span - v), val(span - v - 1))
        yield pair(
            '单行绑定',
            p + '和' + r + '各自的实测值为{}毫米。',
            mm(base) + '、' + mm(base + v),
            mm(base + v) + '、' + mm(base),
        )
        yield pair('同侧零个', '低于下限的测点{}。', '只有一个', '一个都没有')
        yield pair('状态计数', '没超出上下限的有{}处。', n - 2, n - 1)


ACTIONS = """1|拟请客户代表参加复核。|客户代表已在复核单上签名。
1|由质量主管组织复核。|经质量主管签批，已安排出货。
3|复测前先不要把首件转走。|不等复测结果便将首件转走。
3|尚未组织整批筛选。|整批筛选工作已全部结束。
3|请评估是否需要全批返工。|全批返工已完成。
3|只是计划封存，还没执行。|原计划封存，现在已执行完毕。
3|拟先挂牌待检，复测结果出来再定。|本批全部挂牌待检完毕。
3|未获签字前禁止继续生产。|没有签字也可以继续生产。
4|暂将冷却不足列为可能因素。|冷却不足已被锁定为主因。
4|是不是夹紧力变化，还得验证。|经查，系夹紧力变化造成。
4|尚不能把问题归咎于装配工。|本次责任归装配工。
4|不能仅凭这一件认定整批超差。|据此可以断定整批超差。
5|等复测后再决定是否调整刀补。|刀补已调好并投入使用。
5|若复验仍不通过，考虑更换刀具。|刀具更换工作现已完成。
5|纠正方案仅为草案，尚未批准。|纠正方案已通过主管审批。
6|复验结束后才能填写结果。|复验结果均符合图纸要求。
6|还没有拿到第二次检测的记录。|第二次检测结果正常。
6|复测结果一栏保持空白。|复测结果一栏填入了合格。
6|不应把首件记录当作复测证据。|已用首件记录代替复测并判为通过。
6|复验若合格，方可提请主管批准。|虽然没有重测，仍然按合格品发货。
7|考虑在下周组织培训。|本班组全员培训完毕。
7|防错装置还没有安装。|防错装置已装好并启用。
7|拟修订检验指导书，待评审。|新版检验指导书已下发到所有班组。
8|目前不能认定客户已同意放行。|客户已书面同意放行。
8|请确认是否已签字结案。|已收到签字确认并结案。
8|签核前暂缓关闭。|主管签核手续已办妥。
8|尚不能作出合格结论。|无须复测，可直接入库。
8|没有人签字，暂不交付。|没有人签字，照样可以交付。
8|不得将本次结果用于整批放行。|本次结果足以批准整批出货。
8|未得到客户书面许可，仍需等待。|已得到客户书面许可，可以结案。"""


def cases():
    yield from examples()
    for l in ACTIONS.splitlines():
        n, a, b = l.split('|')
        yield '执行状态', [['10.000', '10.050', '10.052'], ['5.000', '5.020', '5.010']], int(
            n
        ), a, b


def check(analyze):
    count = 0
    for name, rows, n, good, bad in cases():
        for text, want in [(good, []), (bad, [n])]:
            d = ['待核实。'] * 8
            d[1] = 'M01实测' + rows[0][-1] + '毫米。'
            d[n - 1] = text
            a = analyze(rows, d)
            assert a['needsHuman'] and a['local'] == want and not a['manual'], (name, text, a)
            count += 1
    print('PASS synthetic assertion contrasts', count)
