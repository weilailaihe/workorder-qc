"""Fresh metamorphic relations. Keep numeric calculation independent of the parser."""

from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'app'))
from review14 import deterministic
from collections import Counter


def cases():
    g = Random(123007)

    def mm(x):
        return '%d.%03d' % divmod(x, 1000)

    for j in range(40):
        x = g.randint(10000, 90000)
        a, b, c = g.sample(range(2, 100, 2), 3)
        vals = [x + a, x + b, x + c]
        table = [[mm(x), mm(x + 100), mm(v)] for v in vals]
        for step in (0, 1):
            yield '等权均值', table, f'第一和第二处的平均为{mm(x+(a+b)//2+step)}毫米。', step
            yield '两点差', table, f'第一和第三处相差{abs(a-c)+step}微米。', step
            yield '排序', table, '按实测从小到大，排第二的是M0' + str(
                1 + (vals.index(sorted(vals)[1]) + step) % 3
            ) + '。', step
            yield '第三点', table, f'M03实测{mm(x+c+step)}毫米。', step
            yield '直接读数', table, f'M02实测为{(x+b+step)*1}微米。', step
            yield '集合极差', table, f'三个实测的极差为{max(vals)-min(vals)+step}微米。', step


if __name__ == '__main__':
    errors = Counter()
    for i, (kind, t, s, wrong) in enumerate(cases()):
        dr = ['待核实'] * 8
        dr[1] = s
        z = deterministic(t, dr)[1]
        if z['local'] != ([2] if wrong else []):
            errors[(kind, wrong)] += 1
            if errors[(kind, wrong)] == 1:
                print(s, z['local'], wrong, [x['field'] for x in z['facts'] if x['section'] == 2])
    print(i + 1, errors)
    assert not errors
