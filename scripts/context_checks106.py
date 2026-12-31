"""Paired local controls for the hand-off patch. No blind data or API calls."""

from itertools import permutations


def verify(analyze):
    base = [['20.005', '20.015', x] for x in ['20.004', '20.015', '20.010', '20.017']]
    total = 0

    def check(n, statement, reject=False, hold=False, rows=base):
        nonlocal total
        draft = ['待核实。'] * 8
        draft[1] = 'M01实测' + rows[0][2] + '毫米。'
        draft[n - 1] = statement
        a = analyze(rows, draft)
        assert a['needsHuman'] and a['local'] == ([n] if reject else []), (statement, a)
        if hold is not None:
            assert a['manual'] == ([n] if hold else []), (statement, a)
        total += 1
        return a

    for order in permutations(range(4)):
        rows = [base[i] for i in order]
        low, edge, middle, high = (order.index(i) + 1 for i in range(4))
        check(4, f'第{low}、{high}点越限方向相反', rows=rows)
        check(4, f'第{low}、{middle}点越限方向相反', True, rows=rows)
        check(4, f'第{edge}点正好到上限', rows=rows)
        check(4, f'第{edge}点正好到下限', True, rows=rows)
        for state, count in [('触限', 1), ('限内', 1), ('越限', 2)]:
            for delta in (0, 1):
                check(6, f'首检表中仅{count+delta}处{state}', bool(delta), rows=rows)
        changed = [r[:] for r in rows]
        changed[edge - 1][2] = '20.014'
        check(6, '首检表中仅一处限内', True, rows=changed)
        check(6, '首检表中仅一处触限', True, rows=changed)
        check(6, '首检表中仅两处限内', rows=changed)
    for n, pending, claim in [
        (3, '准备暂停流转', '已放行整批'),
        (4, '估计与装夹偏斜有关', '已经确定'),
        (4, '模具间隙是排查方向之一', '根因是刀具磨损'),
        (6, '本段不评价结果', '复测已合格'),
        (6, '首检表未附复测数据', '独立复测已完成'),
        (8, '提交主管审批', '本件可关闭'),
    ]:
        check(n, pending)
        for punct in ('，', '；', '。'):
            check(n, pending+punct+claim, True, None)
            check(n, claim+punct+pending, True, None)
    for text in ('10微米', '0.001厘米', '0.010毫米'):
        check(2, '公差带0.010毫米，即'+text)
    for text in ('11微米', '0.010厘米', '0.009毫米'):
        check(2, '公差带0.010毫米，即'+text, True)
    check(2, '公差带0.010毫米，即10', hold=True)
    check(2, 'M01实测20.004接近下限', hold=True)
    for x, bad in [('20.004', False), ('20.005', False), ('20.006', True)]:
        table = [['20.005', '20.015', x]]
        check(3, '首件存在越限或触限', bad, rows=table)
        check(3, '首件存在越限和触限', True, rows=table)
        check(3, '首件未发现越限或触限', not bad, rows=table)
    print('PASS context controls', total)
