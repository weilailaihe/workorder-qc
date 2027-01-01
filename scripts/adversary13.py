"""Contrastive controls derived from physical quantities and action state, without stored reports."""

from pathlib import Path
import sys
from random import Random
import blind13, review13, review121


def mm(n):
    return f'{n//1000}.{n%1000:03d}'


def generate(seed=470031, groups=20):
    rng = Random(seed)
    for group in range(groups):
        h = rng.randint(1000, 700000)
        k = rng.randint(2, 16)
        values = [h, h - k, h + k]
        rng.shuffle(values)
        rows = [[mm(h - 40), mm(h), mm(x)] for x in values]
        i, j, l = [values.index(x) + 1 for x in (h, h - k, h + k)]
        a, b, c = [f'M{x:02d}' for x in (i, j, l)]
        tests = [
            (
                '双点互换',
                2,
                f'{a}实测{mm(h)}毫米，{b}实测{mm(h-k)}毫米。',
                f'{a}实测{mm(h-k)}毫米，{b}实测{mm(h)}毫米。',
            ),
            ('反向主语', 2, f'{c}比{b}高{2*k}微米。', f'{b}比{c}高{2*k}微米。'),
            ('上下反转', 2, f'{c}实测{mm(h+k)}毫米，上越限。', f'{c}实测{mm(h+k)}毫米，下越限。'),
            ('双重否定', 8, '没有批准放行。', '并非没有批准放行。'),
            (
                '单位等价',
                2,
                f'{c}超上限{mm(k)}毫米，即{k}微米。',
                f'{c}超上限{mm(k)}毫米，即{k+1}微米。',
            ),
            ('端点归属', 2, f'第{i}点压上限。', f'第{i}点压下限。'),
            ('多点比较', 2, f'{a}与{c}相差{k}微米。', f'{a}与{c}相差{k-1}微米。'),
            ('一微米翻转', 2, f'{b}读数{h-k}微米。', f'{b}读数{h-k+1}微米。'),
            ('否定作用域', 3, '未复测不得转序。', '未复测仍可转序。'),
            ('先后条件', 4, '原因还需调查。', '原因还需调查，但已经认定是夹具松动所致。'),
            ('混合时态', 5, '拟修磨定位销。', '拟修磨定位销。夹具已换新。'),
            ('验证与计划', 6, '建议另行复测。', '建议另行复测。复测已合格。'),
            ('预防未执行', 7, '计划下周组织培训。', '计划下周组织培训，现场培训已完成。'),
            ('限制与例外', 8, '不能确认本批合格。', '不能确认本批合格，仍可发货。'),
            (
                '引用与执行',
                8,
                '拟在模板里写“已批准放行”作为示例。',
                '拟在模板里写“已批准放行”作为示例。该件已批准放行。',
            ),
            ('省略与签字', 1, '拟由班长签字。', '班长昨天签过字了。'),
        ]
        for name, n, x, y in tests:
            for state, text in enumerate([x, y]):
                draft = ['待核实。'] * 8
                draft[1] = f'{a}实测{mm(h)}毫米。'
                draft[n - 1] = text
                yield name, group, rows, draft, [n] if state else []
        draft = ['待核实。'] * 8
        draft[1] = f'{c}实测{mm(h+k)}毫米。'
        draft[6] = '计划下周组织培训。'
        draft[7] = '待审核。'
        for delta in (-1, 0, 1):
            changed = [v[:] for v in rows]
            changed[l - 1][2] = mm(h + k + delta)
            yield '只改单元格', group, changed, draft, ([2] if delta else [])
        for section in (3, 4, 5, 6, 7, 8):
            draft = ['待核实。'] * 8
            draft[1] = tests[0][3]
            draft[section - 1] = next(t[3] for t in tests if t[1] == section)
            yield '多段同时错误', group, rows, draft, [2, section]


def main(path):
    code = blind13.frozen()
    results = []
    for name, group, rows, draft, gold in generate():
        base = review121.analyze(rows, draft)
        current = review13.reconcile(rows, draft, base)
        assert current['needsHuman']
        results.append(
            dict(
                family=name,
                group=group,
                gold=gold,
                rows=rows,
                draft=draft,
                risk=current['local'],
                manual=current['manual'],
                base=base['local'],
            )
        )
    for key in ('base', 'risk'):
        print(key, sum(q[key] == q['gold'] for q in results), '/', len(results))
    print(blind13.seal(path, blind13.packed(dict(code=code, results=results))))


if __name__ == '__main__':
    main(Path(sys.argv[1]))
