"""v10.1 offline verification. Constructed probes, never external blind results."""

import sys
import json
from pathlib import Path
from decimal import Decimal
from random import Random
from contextlib import ExitStack
from unittest.mock import patch

import blind101 as blind

blind.guarded()
import check10, check93, matrix10
from check93 import draft
from review101 import analyze, review, audit_group
from check10 import ROWS


def mm(n):
    return f'{n//1000}.{n%1000:03d}'


def compare(rows, text, bad, n=2):
    a = analyze(rows, draft(text, n))
    assert a['local'] == ([n] if bad else []) and not a['manual'], (text, a)
    assert a['needsHuman']
    return [f for f in a['facts'] if f['verdict'] == '矛盾或缺证']


def generated():
    rng = Random(173540)
    count = 0
    # Test 12 positions, two sides, three units and five input forms.
    for i in range(12):
        for sign in (-1, 1):
            for factor, unit in [(1, '微米'), (1000, '毫米'), (10000, 'cm')]:
                for form in range(5):
                    lo = rng.randrange(10000, 900000)
                    hi = lo + rng.randrange(22, 240)
                    delta = rng.randrange(1, 21)
                    x = lo - delta if sign < 0 else hi + delta
                    rows = [[mm(lo), mm(hi), mm(lo + j + 1)] for j in range(12)]
                    rows[i][2] = mm(x)
                    row = f'M{i+1:02}'
                    ref = [row + ' 实测', f'第{i+1}点', f'测点{i+1}厚度实测', row + ' 为 ', row + ' '][
                        form
                    ]
                    side = '上限' if sign > 0 else '下限'
                    relation = ('高于' if sign > 0 else '低于') + side

                    def val(v):
                        return format(Decimal(v) / factor, 'f') + unit

                    start = ref + mm(x) + '，'
                    compare(rows, start + relation + val(delta) + '，需复测。', False)
                    wrong = compare(rows, start + relation + val(delta + 1), True)
                    assert any(f['point'] == row and f.get('deltaUm') == delta * sign for f in wrong)
                    wrong = compare(rows, ref + mm(x + sign) + '，' + relation + val(delta), True)
                    assert any(
                        f['field'] == '实测' and f['point'] == row and f['actualUm'] == x for f in wrong
                    )
                    wrong = compare(
                        rows, start + ('低于' if sign > 0 else '高于') + side + val(delta), True
                    )
                    assert any(
                        f['point'] == row and f.get('direction') in ('低于', '高于') for f in wrong
                    )
                    count += 4
    print('PASS constructed point, direction, value and unit variants', count)


def language():
    pairs = [
        (2, 'M01超上限0.012毫米（十二微米）', 'M01超上限0.012毫米（十三微米）'),
        (2, 'M01与M02分别为20.062、20.000', 'M01与M02分别为20.000、20.062'),
        (2, '仅第1点越限', '仅第2点越限'),
        (2, 'M02距上限50微米', 'M02距上限49微米'),
        (2, 'M01 为20.062。该点越限12微米', 'M01 为20.062。该点越限2微米'),
        (2, 'M02 二十点零零零毫米触下限', 'M02 二十点零零三毫米触下限'),
        (2, '单位为厘米，M01为2.0062', '单位为厘米，M01为2.0061'),
        (2, '第1点和第2点均需隔离复测，第三点限内', '第1点和第2点均在限内'),
        (2, '第1点越限，第2点触限，其余限内', '第1点越限，其余限内'),
        (2, 'M02和M03均未越限', 'M02和M03均越限'),
        (3, '复测前不放行', '复测前不放行，但已经出货'),
        (3, '建议隔离', '建议隔离并且已返工'),
        (4, '尚未确认根因', '工装偏移是根因'),
        (4, '请核实是否有客户反馈', '客户反映尺寸偏小'),
        (5, '计划调整参数', '计划调整参数，已把参数改回'),
        (6, '复测合格后再放行', '复测合格，已放行'),
        (6, '若复测合格，再提交审批', '复测已合格，再提交审批'),
        (8, '等待批准再关闭', '等待批准再关闭，但已签字放行'),
    ]
    for n, good, bad in pairs:
        compare(ROWS, good, False, n)
        compare(ROWS, bad, True, n)
    for text in [
        '第1点实测20公斤',
        'M01为20英寸',
        '第1点接近上限',
        '该处结果一样',
        '第1点实测20',
        'M01、M02分别高于和低于基准值',
        '单位是英寸，M01为20.062',
        '第2点实测有点悬',
    ]:
        a = analyze(ROWS, draft(text))
        assert a['manual'] == [2] and a['needsHuman'], (text, a)
    print('PASS paired clauses', 2 * len(pairs), 'manual controls', 8)


def integration():
    doc = dict(
        id='x', draft=draft('M01实测20.062，高于上限12微米，需复测。'), docs=['首检', dict(rows=ROWS)]
    )
    for answer, expected in [
        ({}, None),
        ({'block': [True]}, None),
        ({'block': []}, []),
        ({'block': [2, 6]}, [2, 6]),
    ]:
        r = audit_group([doc], lambda batch: {'x': answer})[0]
        assert r['block'] == expected and r['needsHuman']
    bad = dict(doc, id='y', draft=draft('M01高于上限13微米'))
    calls = []

    def mock(items):
        calls.append([d['id'] for d in items])
        return {'x': {'block': [3]}} if len(calls) == 1 else {'y': {'block': [8]}}

    results = audit_group([doc, bad], mock)
    assert calls == [['x', 'y'], ['y']] and [d['block'] for d in results] == [[3], [2, 8]]
    print('PASS remote failure and objection preservation; mocked only')


def run():
    print('frozen v10.1', blind.frozen())
    generated()
    language()
    integration()
    with ExitStack() as stack:
        for module, names in [
            (check93, ('review', 'audit_group')),
            (check10, ('analyze', 'review', 'blind')),
            (matrix10, ('analyze',)),
        ]:
            for name in names:
                stack.enter_context(patch.object(module, name, globals()[name]))
        check10.diagnostics()
        check10.endpoint()
        check10.rehearsal()
        check93.run()
        before = json.loads((blind.ROOT / 'docs/cases10.json').read_bytes())
        now = matrix10.table()
        assert len(before) == len(now) == 72
        for old, new in zip(before, now):
            assert old[:-1] == new[:-1], new
        print('PASS 72 paired comparisons including 12 SQLite return/retest cases')


if __name__ == '__main__':
    run()
