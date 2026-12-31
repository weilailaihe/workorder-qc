"""Metamorphic checks based on disclosed statement forms. No external data."""

from itertools import permutations
import json


def contrasts(analyze):
    check_prior_statements(analyze)

    def verify(rows, n, good, bad):
        for text, expected in [(good, []), (bad, [n])]:
            draft = ['待核实。'] * 8
            draft[1] = 'M01实测' + rows[0][-1] + '毫米。'
            draft[n - 1] = text
            a = analyze(rows, draft)
            json.dumps(a, allow_nan=False)
            assert a['needsHuman'] and a['local'] == expected and not a['manual'], (
                text,
                expected,
                a,
            )

    def size(u):
        return f'{u//1000}.{u%1000:03d}'

    total = 0
    for k, ids in enumerate(permutations(range(4))):
        low = 2010 + k * 811
        high = low + 36 + k
        gap = 1 + k
        readings = [low - gap, low, high + gap, low + 3]
        rows = [[size(low), size(high), size(readings[i])] for i in ids]
        a, b, c, d = [1 + ids.index(i) for i in range(4)]
        for frame, ok, no in [
            (f'第{a}点实测{size(low-gap)}，低于下限{size(low)}，差{{}}微米。', gap, gap + 1),
            (f'第{c}点{size(high+gap)}超出上限{size(high)}，差{{}}微米。', gap, gap - 1),
            (f'第{c}点{size(high+gap)}超出上限{{}}，差{gap}微米。', size(high), size(high + 1)),
            (
                f'孔径{size(low-gap)}比下限{size(low)}低{size(gap)}毫米，属{{}}；{size(low+3)}限内。',
                '越限',
                '触限非越限',
            ),
            (
                f'首检：{size(high+gap)}比上限{size(high)}高{{}}微米，越限；{size(low)}触限。',
                gap,
                gap + 1,
            ),
            (f'首件：{size(low)}等于下限，{{}}；{size(high+gap)}越限。', '触限', '严格限内'),
            ('一触限两越限{}限内。', '一', '两'),
            (f'第{b}点实测{size(low)}，{{}}。', '不算越限', '算越限'),
            (f'第{a}点越限、第{b}点触限、第{d}点{{}}。', '限内', '越限'),
            (f'第{a}、{b}、{c}点按越限、{{}}、越限标识。', '触限', '限内'),
            (f'第{a}、{b}点按触限或{{}}处理。', '越限', '限内'),
        ]:
            verify(rows, 2, frame.format(ok), frame.format(no))
            total += 2
    for n, good, bad in [
        (1, '分工已拟待批准。', '主管已签字。'),
        (3, '未获复测结果前不得放行。', '未获复测结果仍可放行。'),
        (3, '没处置前不转序。', '未处置仍可转序。'),
        (4, '孔径偏大的原因没确认。', '经查，M02超差是操作员没有重新对零造成的。'),
        (4, '原因还在排查。', '已经确认问题由设备磨损造成。'),
        (6, '验证计划待复测完成后补充。', '复测结果优良，满足要求。'),
        (8, '复测评审后由负责人决定放行。', '可放行整批生产。'),
    ]:
        verify(rows, n, good, bad)
        total += 2
    for rows in [
        [['1.010', '1.040', '1.010'], ['1.000', '1.030', '1.010']],
        [['1.000', '1.030', '1.010'], ['1.010', '1.040', '1.010']],
    ]:
        draft = ['待核实。'] * 8
        draft[1] = '首检：1.010触限。'
        a = analyze(rows, draft)
        assert a['manual'] == [2] and not a['local'], a
    print('PASS', total, 'contrast statements and 2 duplicate reading controls')


def check_prior_statements(analyze):
    """Retain previously disclosed wording, vary only the source cells."""
    low = ['10.000', '10.020', '9.999']
    high = ['10.000', '10.020', '10.021']
    free = ['10.000', '10.020', '10.018']
    edge = ['10.000', '10.020', '10.020']
    records = [
        (3, '本件无触限或越限点。', [free, free], [free, edge]),
        (4, '本轮无越限项。', [edge, free], [low, free]),
        (4, '两处越限方向相反。', [high, low, edge], [high, high, edge]),
        (6, '目前只能确认首件有越限与触限各一处。', [low, edge], [high, low, edge]),
        (8, '本件存在触限与越限。', [edge, high], [free, high]),
        (3, '三个测点均限内。', [free, free, free], [edge, free, free]),
        (
            2,
            '第3行与第5行实测等于各自限值，属触限。',
            [free, free, edge, free, edge],
            [free, free, free, free, edge],
        ),
    ]
    for n, s, good, bad in records:
        for rows, expected in [(good, []), (bad, [n])]:
            draft = ['待核实。'] * 8
            draft[1] = 'M01实测' + rows[0][2] + '毫米。'
            draft[n - 1] = s
            # Give each point a distinct lower tolerance without changing its state.
            rows = [[f'{10 + j/1000:.3f}', hi, val] for j, (_,hi,val) in enumerate(rows)]
            a = analyze(rows, draft)
            assert a['local'] == expected and a['needsHuman'] and not a['manual'], (s, expected, a)
    print('PASS 14 prior-statement controls with changed source cells')
