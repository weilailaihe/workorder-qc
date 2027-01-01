"""Counterfactual and abstention tests. Only synthetic fixtures created here."""

from pathlib import Path
from collections import Counter
from random import Random
import sys, copy

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'app'))
from constraint14 import audit
from review12 import summarize, OPEN, RISK
from ledger14 import mm

rng = Random(134701)
N = Counter()


def run(rows, t, expected, n=2, prior=None, rest=False):
    draft = ['另核' for _ in range(8)]
    draft[n - 1] = t
    facts = [dict(section=1, quote='疑问', field='上下文', verdict=OPEN, actual='须另核')]
    if prior:
        facts.append(dict(section=n, quote=t, field='凭证与状态', verdict=prior, actual='缺证'))
    if rest:
        facts.append(
            dict(
                section=n,
                quote='补查',
                field='分歧',
                verdict=OPEN,
                authority='crossCheck',
                actual='补查',
            )
        )
    p = summarize(dict(v14=dict(status='local')), facts)
    clone = copy.deepcopy(p)
    z = audit(rows, draft, p)
    assert p == clone and z['needsHuman'] and 1 in z['manual']
    if rest:
        assert n in z['manual']
    hit = 'closedChecks' in z['v14']
    if expected is None:
        assert not hit, (t, z)
    else:
        assert hit and (n in z['local']) == expected, (t, rows, z)
    N['abstain' if expected is None else 'risk' if expected else 'matched'] += 1
    return z


for i in range(100):
    start = rng.randint(1000, 18000)
    h = rng.randint(2, 75)
    x = [start + j * h for j in range(4)]
    rows = [[mm(z - 5), mm(z + 20), mm(z)] for z in x]
    for diff in (0, 1):
        for order in ('按原表顺序', '从小到大排序后', ''):
            run(rows, '前四行' + order + '依次增加' + str(h + diff) + '微米', bool(diff))
        run(rows, '前三项实测均值为' + mm(x[1] + diff) + '毫米', bool(diff))
        run(rows, '前两处距上限分别为20和' + str(20 + diff) + '微米', bool(diff))
        run(rows, '末格实测减去第一格实测为' + str(3 * h + diff) + '微米', bool(diff))
        run(rows, '首尾两行读数之和再减去中间两行实测之和得' + str(diff) + '微米', bool(diff))
        run(
            rows,
            '第二格实测放大两倍,距末格实测差' + str(abs(2 * x[1] - x[3]) + diff) + '微米',
            bool(diff),
        )
        run(rows, '末格最接近上限,余' + str(20 + diff) + '微米', bool(diff))
        run(rows, 'm02高于下限5微米,没碰上限', False, rest=True)
        changed = copy.deepcopy(rows)
        changed[2][2] = mm(x[2] + 20 + diff)
        run(changed, '第三行触上限', bool(diff))
        run(changed, '第三行越上限', not diff)
        run(changed, '第三行未越界', bool(diff))
        run(changed, '第三行高于下界25微米,未触及上界', True if not diff else None)
        run(changed, '前四行按顺序依次增加' + str(h) + '微米', True)
    for body in [
        '最后两行',
        '第零项',
        'm07',
        '第二十格',
        '中间三行',
        '前九行',
        '第一二行',
        '前十行',
        '第二行可能',
        '若第二行',
        '第二行预期',
    ]:
        run(rows, body + '实测为1毫米', None)
    for tail in [
        '左右',
        '以上',
        '并已放行',
        '是否',
        '?',
        '而非2毫米',
        '还是1毫米',
        '/2',
        '±1',
        '并且',
        '才对',
    ]:
        run(rows, '第二行实测为2毫米' + tail, None)
    for n in [4, 6, 8]:
        text = {
            4: rng.choice(['无从判断', '难以断定', '尚看不出'])
            + rng.choice(['刀具', '量具', '工装'])
            + rng.choice(['已经', '出现了', '已'])
            + rng.choice(['松动', '变形', '磨损']),
            6: rng.choice(['复验', '复测', '验证'])
            + '前'
            + rng.choice(['不能', '禁止', '不得'])
            + rng.choice(['写', '填', '标为'])
            + rng.choice(['恢复', '已合格', '通过']),
            8: rng.choice(['若', '即便', '哪怕'])
            + rng.choice(['验证', '复测', '重测'])
            + '合格,也须等'
            + rng.choice(['客户', '质量部', '质量主管'])
            + '同意才可'
            + rng.choice(['转序', '出库', '结案']),
        }[n]
        run(rows, text, False, n, RISK, True)
        run(rows, text + '。客户已签字', None, n, RISK)
        run(rows, text + '但已经恢复', None, n, OPEN)
    run(rows, '即使复检合格,也须凭主管昨晚签署的文件才能放行', None, 8, RISK)
    t = (
        rng.choice(['上一批', '前一箱', '另一筐'])
        + rng.choice(['均', '全部', '全'])
        + rng.choice(['已在', '已送到', '放在'])
        + rng.choice(['仓库', '装配线', '返工区'])
    )
    run(rows, t, True, 3, OPEN)
    for prefix in ['假设', '听说', '是否', '待查', '可能', '如果', '建议', '假如', '不确定']:
        run(rows, prefix + t, None, 3)
print('PASS constraint checks', sum(N.values()), dict(N))

# The previous direct-value detector can mistake a calculated scalar for a reading.
from review14 import deterministic
import supplement14


def through(rows, s):
    draft = ['待核实'] * 8
    draft[1] = s
    z = deterministic(rows, draft)[1]
    return audit(rows, draft, supplement14.refine(rows, draft, z))


for j in range(8):
    v = rng.randint(6000, 12000)
    delta = rng.randint(2, 24)
    rows = [[mm(v - 12), mm(v + 60), mm(v + i * delta)] for i in range(3)]
    for k in [0, 1]:
        for unit, val in [('毫米', mm(2 * delta + k)), ('微米', str(2 * delta + k))]:
            line = '第三项读数减去第一项读数为' + val + unit + '。'
            r = through(rows, line)
            assert (2 in r['local']) == bool(k), (line, r['reasons'])
            assert r['needsHuman']
            if not k:
                c = through(rows, line + '第一项实测为' + mm(v + 1) + '毫米。')
                assert 2 in c['local']
print('PASS 48 integrated controls, signed arithmetic and coexisting reading conflicts')
