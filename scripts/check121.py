"""Reuse earlier controls with the current entry points, preserving original tests."""

import blind121
import review121
import check11
import check106
from unittest.mock import patch
from contextlib import ExitStack


def new_controls():
    rows = [['10.000', '10.020', '10.020'], ['10.000', '10.020', '9.995']]
    pairs = [
        (2, 'M01实测10.020压上限', 'M01实测10.020压下限'),
        (2, 'M01和M02相差25微米', 'M01和M02相差24微米'),
        (2, 'M02 9.995低于下限10.000计0.005', 'M02 9.995低于下限10.000计0.015'),
        (4, '可能由操作员未按规定操作造成', '操作工未按规程调机是根因'),
        (5, '建议按第2点偏低5微米调整', '建议按第2点偏低6微米调整'),
        (6, '不确认整件合格', '仅据M01可确认整件合格'),
        (7, '不能判定本批无风险', '本批无风险'),
        (8, '尚无审核签认', '未经审核即放行'),
        (8, '待签认后关闭', '复测结果未出可以放行'),
        (8, '草稿待审核', '草稿待审核并允许出货'),
        (8, '不得放行', '先放行后审批'),
        (8, '禁止未经审核就放行', '未经审核就放行'),
        (3, '未复测不得直接放行', '未复测仍直接放行'),
        (8, '不批准放行', '不确认整件合格但本批无风险'),
    ]
    for n, plan, bad in pairs:
        for expected, s in enumerate((plan, bad)):
            draft = ['待核实。'] * 8
            draft[n - 1] = s + '。'
            z = review121.analyze(rows, draft)
            assert z['needsHuman'] and (n in z['local']) == bool(expected), (s, z['local'])
    print('PASS composed controls', 2 * len(pairs))


def verify():
    new_controls()
    from switch121 import compare

    changes = list(compare(review121.analyze))
    assert len(changes) == 240 and not any(x['fp'] or x['fn'] or x['pending'] for x in changes)
    print('PASS 240 paired table interventions')
    for n, text in [(3, '拟对第2测点隔离复测，第1测点可正常流转。'), (8, '待签认，先复核放行记录。')]:
        draft = ['待核实。'] * 8
        draft[n - 1] = text
        a = review121.analyze([['2.500', '2.800', '2.640'], ['2.500', '2.800', '2.800']], draft)
        assert n not in a['local'] and a['needsHuman'], text
    for text in [
        '不能确认该批合格，但已经批准放行',
        '无从断定该批合格，仍可发货',
        '已发运',
        '已出库',
    ]:
        draft = ['待核实。'] * 7 + [text]
        assert 8 in review121.analyze([['10.000', '10.020', '10.024']], draft)['local'], text
    with ExitStack() as stack:
        for mod in (check11, check106):
            for name in ('analyze', 'review', 'audit_group'):
                if hasattr(mod, name):
                    stack.enter_context(patch.object(mod, name, getattr(review121, name)))
        stack.enter_context(patch.object(check106, 'blind', blind121))
        check11.verify()
        check106.run()


if __name__ == '__main__':
    verify()
