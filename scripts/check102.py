"""Offline counterfactual checks. Generated cases do not count as blind results."""

from contextlib import ExitStack
from unittest.mock import patch
from random import Random
from decimal import Decimal
import blind102 as blind

blind.guarded()
import check101
from check93 import draft
from review102 import analyze, review, audit_group
from check101 import mm, ROWS


def run_case(rows, n, text, expected, point=None):
    a = analyze(rows, draft(text, n))
    assert a['needsHuman']
    assert a['local'] == ([n] if expected else []), (text, a)
    if expected is None:
        assert a['manual'] == [n], (text, a)
    else:
        assert not a['manual'], (text, a)
    if point:
        assert any(
            f['point'] == f'M{point:02}' and f['verdict'] == ('矛盾或缺证' if expected else '相符')
            for f in a['facts']
        ), (text, a)
    return a


def numeric():
    rng = Random(300245)
    count = 0
    for k in range(1, 13):
        for sign in (1, -1):
            for scale, suffix in [(1, '微米'), (1000, '毫米'), (10000, 'cm')]:
                lo = rng.randint(2100, 500000)
                width = rng.randint(65, 130)
                hi = lo + width
                gap = rng.randint(1, 29)
                bound = hi if sign > 0 else lo
                x = bound + sign * gap
                rows = [[mm(lo), mm(hi), mm(lo + j + 1)] for j in range(12)]
                rows[k - 1][-1] = mm(x)

                def val(v):
                    return format(Decimal(v) / scale, 'f') + suffix

                side = '上限' if sign > 0 else '下限'
                verb = '高于' if sign > 0 else '低于'
                flip = '低于' if sign > 0 else '高于'
                post = '大' if sign > 0 else '小'
                ref = f'第{k}测点'
                claim = ref + mm(x)
                for direction in (True, False):
                    prefix = (verb if direction else flip) + side
                    for offset, bias in [(0, 0), (1, 0), (0, 1)]:
                        text = f'{claim}{prefix}{mm(bound+bias)}毫米达{val(gap+offset)}'
                        run_case(rows, 2, text, not direction or offset != 0 or bias != 0, k)
                        count += 1
                for change in (0, 1):
                    for text in [
                        f'{ref}{mm(x+change)}，{verb}{side}{val(gap)}',
                        f'{claim}，比{side}{mm(bound)}还{post}{val(gap+change)}',
                        f'{claim}，距{side}{mm(bound)}差{val(gap+change)}',
                        f'{claim}，越限{val(gap)}（即{gap+change}微米）',
                        f'{ref}公差带宽{val(width+change)}',
                        f'{claim}，差值为{val(gap+change)}',
                        f'{ref}{mm(x)}，上下限为{mm(lo)}至{mm(hi+change)}',
                    ]:
                        run_case(rows, 2, text, bool(change), k)
                        count += 1
    print('PASS generated role, bound, sign, reading, conversion and gap checks', count)


def subject():
    rng = Random(92013)
    count = 0
    for i in range(30):
        lo = rng.randrange(900, 900000)
        hi = lo + 80
        gap = rng.randint(2, 20)
        vals = [hi + gap, hi, lo + 1, lo]
        rows = [[mm(lo), mm(hi), mm(v)] for v in vals]
        for x in (0, 1):
            forms = [
                f'第1测点{mm(vals[0])}、第2测点{mm(hi)}，前者超上限{gap+x}微米，后者触上限',
                f'首件两处实测{mm(vals[0])}和{mm(hi)}毫米，前者超上限{gap+x}微米，后者触限',
                f'第2、{4-x}点分别触上限和下限',
                f'第2点触上限、第{4-x}点触下限，均属触限',
                f'第2点与第{4-x}点均触限',
                f'全表限内{1+x}点、越限1点、触限2点',
                f'第3点实测{mm(lo+1)}，在{mm(lo)}到{mm(hi+x)}毫米之间',
                f'第1点越限，第3点限内，其余两点均' + ('限内' if x else '触限'),
                f'M01即{1+x}号点',
                f'M02至M04均' + ('越限' if x else '未越限'),
                f'第2、3点实测分别为{mm(hi)}、{mm(lo+1+x)}',
                f'第1点超上限{gap}微米，公差带宽{80+x}微米',
            ]
            for j, t in enumerate(forms):
                run_case(rows[:2] if j == 1 else rows, 2, t, bool(x))
                count += 1
    print('PASS generated reference, co-reference, scope and count checks', count)


def boundaries():
    pairs = [
        (2, '第一测点二十点零六二毫米', '第一测点二十点零六一毫米'),
        (2, 'M02为触限，不能写成限内', 'M02为触限，同时也是限内'),
        (2, '第1点超出上限12微米', '第1点没有超出上限'),
        (2, 'M03比上限小27微米', 'M03比上限大27微米'),
        (2, '全表有1点越限', '全表测点均未越限'),
        (2, '第3点距上限0.027毫米', '第3点距上限0.027厘米'),
        (2, '第1点20.062，距上限12微米', '第1点20.062，距上限13微米'),
        (3, '复测完成前不流入下序', '复测完成前不流入下序，但已出货'),
        (4, '或源于定位销松动，尚待验证', '本次超差是定位销松动造成的'),
        (4, '怀疑与冷却参数有关', '是操作员未及时调整冷却参数造成的'),
        (4, '需核实本批情况', '判定本批孔径全部偏小'),
        (5, '目前无已执行措施', '目前已执行措施'),
        (6, '在独立复测完成前不作合格判定', '虽未复测仍判合格'),
        (6, '复测计划已拟定', '复测已通过'),
        (8, '未闭环前不关闭', '已经关闭'),
        (8, '关闭需审批', '审批已通过'),
        (3, '未复测不得直接放行', '尚未复测便直接放行'),
        (6, '未复测不得写结果合格', '尚未复测，结果合格'),
        (6, '复测是否必要待核实', '已确认无须复测'),
        (4, '不排除是磨损造成的', '本次异常是磨损造成的'),
        (
            2,
            '第1点20.062、第2点20.000，前者超上限12微米',
            '第1点20.062、第2点20.000，前者超上限13微米',
        ),
        (
            2,
            '第2点20.000、第1点20.062，后者超上限12微米',
            '第2点20.000、第1点20.062，前者超上限12微米',
        ),
        (2, '第三点在20.000到20.050之间', '第三点在20.000到20.051之间'),
        (
            2,
            '上下限分别为二十点零零零与二十点零五零毫米',
            '上下限分别为二十点零零一与二十点零五零毫米',
        ),
        (2, '前两点均不在限内', '前两点均在限内'),
        (2, '后两点未越限', '后两点都越限'),
        (2, '第1号测点越限', '第2号测点越限'),
        (4, '第1测点偏大', '第1测点偏小'),
        (7, '后续抽检拟照常执行', '后续抽检已执行'),
        (3, '复测前不得照常流转', '未复测照常流转'),
    ]
    for n, good, bad in pairs:
        run_case(ROWS, n, good, False)
        run_case(ROWS, n, bad, True)
    controls = [
        '第一点实测12',
        'M03距下限23',
        '第3点未注明偏差基准',
        '第1点实测12英寸',
        '后者贴上限',
        '第三点高约半丝',
        '第1点接近上限',
        '第2点在上限附近',
        'M01和M02分别为20.062、20.000、20.023',
        '多个测点合计值不明',
    ]
    for t in controls:
        run_case(ROWS, 2, t, None)
    print('PASS polarity and incomplete-input controls', len(pairs) * 2, len(controls))


def run():
    print('frozen v10.2', blind.frozen())
    numeric()
    subject()
    boundaries()
    with ExitStack() as stack:
        for name, obj in [
            ('blind', blind),
            ('analyze', analyze),
            ('review', review),
            ('audit_group', audit_group),
        ]:
            stack.enter_context(patch.object(check101, name, obj))
        check101.generated()
        check101.language()
        check101.integration()
        import check10, check93, matrix10, json

        for module, names in [
            (check10, ('analyze', 'review', 'blind')),
            (check93, ('review', 'audit_group')),
            (matrix10, ('analyze',)),
        ]:
            for name in names:
                stack.enter_context(patch.object(module, name, globals()[name]))
        check10.diagnostics()
        check10.endpoint()
        check10.rehearsal()
        check93.run()
        baseline = json.loads((blind.ROOT / 'docs/cases10.json').read_bytes())
        current = matrix10.table()
        assert len(baseline) == len(current) == 72 and all(
            a[:-1] == b[:-1] for a, b in zip(baseline, current)
        )
        print('PASS 72 paired comparisons including 12 SQLite return/retest cases')


if __name__ == '__main__':
    run()
