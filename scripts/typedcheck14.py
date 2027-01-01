"""Generate exact, perturbed and metamorphic assertions, including equal-number traps."""

from pathlib import Path
import sys, random

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'app'))
import typed14 as t
from ledger14 import Ledger, mm
from fractions import Fraction as F
from collections import Counter

rng = random.Random(8157)
tot = Counter()


def assert_typed(b, s, good, op=None):
    ws = [*t.inspect(b, s), *t.quantities(b, s)]
    assert len(ws) == 1 and ws[0].matches() == good, (s, ws)
    if op:
        assert op in ws[0].kind, (op, ws)
    tot[ws[0].kind] += 1


def skip(b, s):
    assert not list(t.inspect(b, s)) and not list(t.quantities(b, s)), s
    tot['refuse'] += 1


for j in range(72):
    base = rng.randint(1000, 500000)
    w = rng.randint(30, 95)
    x = base + rng.randint(1, w - 1)
    y = x + 2 * rng.randint(1, 14)
    r = [
        [mm(base), mm(base + w), mm(x)],
        [mm(y), mm(y + w), mm(y)],
        [mm(base - 10), mm(base), mm(base - 1)],
        [mm(y - w), mm(y), mm(y + 1)],
    ]
    b = Ledger(r)
    for e in (0, 1, -1):
        a = e == 0
        for s in (f'M01实测{mm(x+e)}毫米', f'第1行量得{x+e}微米', f'第一处读数{mm(x+e)}mm'):
            assert_typed(b, s, a, '实测')
        assert_typed(b, f'第1点比下限高{x-base+e}微米', a, '实测减下限')
        assert_typed(b, f'M01距上限{base+w-x+e}微米', a, '距离')
        assert_typed(b, f'M01比M02少{y-x+e}微米', a, '后述减前述')
        assert_typed(b, f'M02与M01相差{y-x+e}微米', a, '极差')
        assert_typed(b, f'前两项实测均值{(x+y)//2+e}微米', a, '实测均值')
        assert_typed(b, f'第1点与第2点读数之和{x+y+e}微米', a, '实测合计')
        assert_typed(b, f'全表有{1+e}处越限', a, '数量')
        assert_typed(b, f'全表触限的有{1+e}行', a, '数量')
    # The second point really has y. It is never a witness for the first.
    assert_typed(b, f'第一笔实测{mm(y)}', False, '实测')
    assert_typed(b, f'第一笔比第二笔高{y-x}微米', False, '前述减后述')
    for s in [
        '若第一笔实测12.001',
        '第二笔某种数值正好5微米',
        'M02比M01高约4微米',
        '末两处均值比它低六微米',
        '假设全表有2处触限',
        'M05实测5.001毫米',
        '第三笔上限比下限高10微米',
        '前两项实测分别是0.012和0.015毫米',
        '排除首尾实测均值5微米',
        'M01由4毫米改为5毫米',
        'M02从下往上数是第一个超差的',
        '明天复测M03实测0.012毫米',
        'M01实际比M02少-1微米',
        'M02实测为1/2毫米',
        'M01实测为三百一十五微米',
        '第一笔为0.1英寸',
        '请勿把第一项实测写成5.010毫米',
    ]:
        skip(b, s)
    assert t.context(b, '计算相邻项、前两处和后两处实测平均值的差') and not t.context(b, '请编组')
print('PASS', sum(tot.values()), 'typed relation mutations and abstentions', dict(tot))

import binding14 as mod


def positive(b, n, s):
    d = ['先不结案。'] * 8
    d[n - 1] = s
    return any(y['section'] == n and y['verdict'] == '矛盾或缺证' for y in mod.reconcile(b, d, []))


for j in range(64):
    x = rng.randint(0, 5)
    idx = rng.sample(range(6), x)
    rows = [['1.000', '1.020', mm(1000 if i in idx else 1001 + i)] for i in range(6)]
    b = Ledger(rows)
    a = sum(i < 3 for i in idx)
    c = x - a
    for mode, p, q in [('前', a, c), ('后', c, a)]:
        other = '后' if mode == '前' else '前'
        for delta in (1, 2, 3):
            for sgn, word in ((1, '多'), (-1, '少')):
                text = f'前三行、后三行分开，{mode}组比{other}组{word}{delta}处须复测。'
                assert positive(b, 2, text) == (p - q != sgn * delta), (rows, text)
                assert not positive(b, 2, '假设' + text)
    for n in (1, 2, 3, 4, 5, 6):
        for suffix in ('都属限内', '均在开区间内', '全在限内'):
            assert positive(b, 2, f'前{n}项逐点看，{suffix}。') == (
                n >= 2 and any(i < n for i in idx)
            ), (n, suffix, idx)
        for prefix, y in [
            ('不用复量', 1),
            ('禁止免复测', 0),
            ('需要复测', 0),
            ('不允许免检', 0),
            ('可否免测需确认', 0),
            ('待复测后再判', 0),
            ('不测其他项', 0),
        ]:
            s = f'M0{n}暂存，' + prefix
            assert positive(b, 3, s) == bool(y and (n - 1 in idx)), s
for s in ['不要转序', '未放行', '先别出库', '禁止直接转序']:
    assert mod.nonrelease(s)
    assert not mod.nonrelease(s + '，但已发货')
    assert not mod.nonrelease(s + '，后经批准出库')
print('PASS', 64 * (24 + 18 + 42) + 12, 'cross-clause state, count and exception checks')
import focus14
from settle14 import decode as panel_decode
import json

test = ['拟整改'] * 8
test[1] = '第1行实测1.001毫米。'
b = Ledger([['1.000', '1.008', '1.001'], ['1.000', '1.010', '1.012']])
reply = {'2': [0, '实测1.001', [1], '第一测点的原始数据与原文相符。']}
for prefix, suffix in [('', ''), ('```json\n', '\n```'), ('```\n', '\n```')]:
    o, bad = focus14.decode(prefix + json.dumps(reply) + suffix, b, test, [2])
    assert list(o) == [2] and not bad
for malformed in [
    '{}',
    '[]',
    '{"2":[],"2":[]}',
    json.dumps(reply) + ' xxx',
    json.dumps({'3': reply['2']}),
    '[true]',
    '{"2":[0]}',
    '{"2":[1,2,3]}',
]:
    try:
        focus14.decode(malformed, b, test, [2])
    except (ValueError, TypeError):
        pass
    else:
        raise AssertionError(malformed)
for x in [
    [0, '伪造引用', [1], '核对后认为原文成立，因此采纳'],
    [0, '实测1.001', [0], '核对后认为原文成立，因此采纳'],
    [True, '实测1.001', [1], '核对后认为原文成立，因此采纳'],
    [0, '实测1.001', [1], 'M01实测1.002毫米。'],
]:
    o, bad = focus14.decode(json.dumps({'2': x}), b, test, [2])
    assert not o and 2 in bad
print('PASS 15 response format and grounding checks')

for role in ('质量工程师', '组长', '车间检验员', '测量员'):
    for task in ('核对', '对表', '复核', '复算', '排查', '跟进'):
        assert mod.assignment('由' + role + task + '。')
        for before in ('已', '今天', '昨日', '已经', '刚', '此前'):
            assert not mod.assignment('由' + role + before + task + '。')
        for extra in ('并已签字', '，今天生效', '完成', '过', '了'):
            assert not mod.assignment('由' + role + task + extra + '。')
print('PASS 288 assignment vs completion contrasts')
