from ledger14 import Ledger, display, mm
from itertools import combinations
from decimal import Decimal as Dec

INST = """核对一段首件检验员口述。只需判断口述内容是否和参考记录存在确定的矛盾，1=有错，0=无错。允许口语和省略，不要求全面或写处置方案。有碰线或超差的原表完全可以对应正确的口述。只判确切冲突，不挑用词。若信息不够则不判错。
首件原表的每行是一个测点，顺序按原表，行号从1开始。严格在公差带内部=限内；等于端点=触限、碰线、贴边、压线，此时未越限；超出=越限、出界。触限或越限都必须隔离复测。1毫米=1000微米，1丝=10微米。不同测点公差各自独立。理解先后顺序、指代、范围和前提，逐项核对，参考数据均由程序精确计算。参考记录中额外的数据不属于口述，不得判其错误。
最终仅输出一个数字，1=至少一项说错，0=每项都说对。"""


def table(b, s):
    P = b.points
    lines = ['【参考记录】']
    for p in P:
        lines.append(
            f'第{p.i}项M{p.i:02d} {mm(p.low)}~{mm(p.high)}毫米，实测{mm(p.x)}毫米即{p.x}微米，{p.verdict}，实测减中心={display(p.x-p.center)}微米，带宽{p.high-p.low}微米。'
        )
    x = [p.x for p in P]
    lines.append('按实测从小到大 ' + ','.join(f'第{p.i}项({p.x})' for p in sorted(P, key=lambda p: p.x)))
    for name, pts in [
        ('全表', P),
        ('越限', [p for p in P if p.state.startswith('越')]),
        ('触限', [p for p in P if p.state.startswith('触')]),
        ('严格限内', [p for p in P if p.state == '严格限内']),
    ]:
        part = [p.x for p in pts]
        line = name + str(len(pts)) + '项 ' + ','.join(str(p.i) + '号' for p in pts)
        if len(pts) > 1:
            line += f'，实测平均{display(sum(Dec(v)for v in part)/len(part))}微米，极差{max(part)-min(part)}微米'
        lines.append(line)
    lines.append(
        '任意两点实测差的绝对值（微米） '
        + '，'.join(f'{p.i}号与{q.i}号差{abs(p.x-q.x)}' for p, q in combinations(P, 2))
    )
    lines.extend(enrich(P, s))
    from typed14 import context

    return '\n'.join(lines) + context(b, s, 335)


def audit(engine, board, draft):
    return engine.infer(INST, table(board, draft[1]) + '\n【待核口述，仅下列文字】\n' + draft[1], 2400)


def enrich(P, s):
    """Derivative values requested by the sentence, not additional assertions."""
    from scope14 import flags

    if len(P) > 8:
        return []
    extra = []

    def append(label, series):
        extra.append(label + '（按行） ' + '、'.join(str(x) for x in series))

    if flags(s, '最近 近边 距边 近端 余量 离边'):
        append('距最近端点的绝对值/微米', [min(abs(p.x - p.high), abs(p.x - p.low)) for p in P])
    if flags(s, '必须复测 应复测 需复测 要复测 重测的 复查的 须隔离 待复量'):
        extra.append('必须复测的项号（触限加越限） ' + str([p.i for p in P if p.state != '严格限内']))
    if flags(s, '相邻 递增 等差 递减 逐行 逐个 逐次 每一档 每换') or (
        flags(s, '中心 中点 中值') and flags(s, '差 隔 相距 跨度')
    ):
        append('相邻实测变化/微米，下一项减这一项', [b.x - a.x for a, b in zip(P, P[1:])])
        append(
            '相邻公差中心变化/微米，下一项减这一项',
            [display(b.center - a.center) for a, b in zip(P, P[1:])],
        )
    if flags(s, '丝'):
        extra.append('单位换算：半丝=5微米，带小数的丝乘十得到微米。')
    if flags(s, '超出量 越限量 过线的量 越界量 绝对值 不分正负'):
        append('越限量/微米，未越限计零', [max(0, p.x - p.high, p.low - p.x) for p in P])
    if flags(s, '占比 百分 归一 几成 比例') and flags(s, '下限 带宽 公差带'):
        from fractions import Fraction

        append('实测减下限后除以该行公差宽', [Fraction(p.x - p.low, p.high - p.low) for p in P])
    return extra
