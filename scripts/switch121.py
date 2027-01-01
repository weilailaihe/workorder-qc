"""Interventions on tables alone. Both variants receive the same sentence."""

from decimal import Decimal
from random import Random


def mm(n):
    return f'{n//1000}.{n%1000:03}'


def interventions():
    rng = Random(329580)
    for sample in range(30):
        a = rng.randint(13000, 72000)
        b = a + 2 * rng.randint(40, 100)
        x = a + rng.randint(4, 24)
        y = b - rng.randint(8, 25)
        z = b + rng.randint(3, 11)
        order = list(range(3))
        rng.shuffle(order)
        i, j, k = order
        names = [f'M{n+1:02}' if sample % 2 else f'第{n+1}点' for n in order]
        u, v, w = names
        rows = [None] * 3
        for index, num in zip(order, [x, y, z]):
            rows[index] = [mm(a), mm(b), mm(num)]

        def modify(index, column, num):
            r = [row[:] for row in rows]
            r[index][column] = mm(num)
            return r

        swap = modify(i, 2, y + 1)
        yield '测点排序', 4, f'{u}的实测值低于{v}', rows, swap
        yield '极差', 2, f'全表实测极差为{z-x}微米', rows, modify(k, 2, z + 1)
        yield '限值中心', 2, f'{u}公差带中心值为{mm((a+b)//2)}毫米', rows, modify(i, 1, b + 2)
        yield '公差宽度', 2, f'{v}的公差带宽度为{b-a}微米', rows, modify(j, 0, a + 1)
        yield '实测排序', 2, f'全表实测最大值出现在{w}', rows, modify(k, 2, x + 1)
        yield '差额依据', 5, f'拟参照{w}高于上限{z-b}微米的偏差调节工装', rows, modify(k, 1, b - 1)
        yield '限内间距', 4, f'{v}距上限还有{b-y}微米', rows, modify(j, 2, y - 1)
        yield '两点差', 2, f'{u}与{v}的读数相差{y-x}微米', rows, modify(j, 2, y + 1)


def compare(analyzer):
    for cat, n, s, rows, other in interventions():
        draft = ['待核实。'] * 8
        draft[n - 1] = s + '。'
        a, b = [analyzer(r, draft) for r in (rows, other)]
        assert a['needsHuman'] and b['needsHuman']
        yield dict(
            category=cat,
            section=n,
            statement=s,
            original=rows,
            changed=other,
            fp=n in a['local'],
            fn=n not in b['local'],
            pending=n in a['manual'] or n in b['manual'],
        )
