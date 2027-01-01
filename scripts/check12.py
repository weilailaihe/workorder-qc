"""Reuse earlier controls with the current entry points, preserving original tests."""

import blind12
import review12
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
            z = review12.analyze(rows, draft)
            assert z['needsHuman'] and (n in z['local']) == bool(expected), (s, z['local'])
    print('PASS composed controls', 2 * len(pairs))


def verify():
    new_controls()
    with ExitStack() as stack:
        for mod in (check11, check106):
            for name in ('analyze', 'review', 'audit_group'):
                if hasattr(mod, name):
                    stack.enter_context(patch.object(mod, name, getattr(review12, name)))
        stack.enter_context(patch.object(check106, 'blind', blind12))
        check11.verify()
        check106.run()


if __name__ == '__main__':
    verify()
