import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
from scope15 import *
from ledger14 import Point
import random

rng = random.Random(22783)
total = 0


def assertcheck(value, ok, label):
    global total
    total += 1
    assert value is not None and bool(value.ok) == ok, (label, ok, value)


for i in range(125):
    x = rng.randint(10000, 80000)
    w = 2 * rng.randint(25, 55)
    gap1 = rng.randint(2, 13)
    gap2 = rng.randint(2, 15)
    P = tuple(
        Point(j + 1, x, x + w, v)
        for j, v in enumerate((x - gap1, x + gap1, x + w + gap2, x + w - gap2))
    )
    for k in (0, 1):
        s = f"首尾两行相差{P[-1].x-P[0].x+k}微米"
        assertcheck(measures(P, parts(s)), not k, s)
        s = f"一二号距本组公差带中点各{gap1}微米"
        assertcheck(measures(P, parts(s)), False, s)
        s = f"前两项分居下限两侧，各隔{gap1+k}微米"
        assertcheck(measures(P, parts(s)), not k, s)
        s = f"第一行超出量与第二行余量是否各有{gap1}微米"
        assert measures(P, parts(s)) is None
        s = f"请隔离，除第{1+k}行外全部重测"
        assertcheck(events(P, 3, s), bool(k), s)
        s = f"前两行相隔{(2*gap1+k)/1000:.3f}毫米"
        assertcheck(measures(P, parts(s)), not k, s)
        s = f"一二行相隔{2*gap1+k}微米"
        assertcheck(measures(P, parts(s)), not k, s)
        s = "所有数据是否为真？"
        assert measures(P, parts(s)) is None
for n, examples in [
    (
        3,
        [
            "请放行",
            "请直接出库",
            "请隔离，除十八号外复测",
            "请跳过第1件",
            "请免检",
            "请不要隔离",
            "疑似已隔离",
            "若已隔离，请放行",
        ],
    ),
    (
        4,
        [
            "建议按已查明的原因纠正",
            "确实有问题吗？",
            "可能确实发热",
            "若查明问题再调试",
        ],
    ),
    (5, ["请补写已完成的工序", "请绕过复核", "如果都完成了再出货"]),
    (
        6,
        [
            "复测是否合格",
            "还未复测",
            "复测通过后再议",
            "计划复验合格后归档",
            "如果复验没有触线则继续",
            "试件并未复验",
        ],
    ),
    (8, ["建议结案", "待签后放行", "不忙销项，工件已经交付"]),
]:
    for s in examples:
        c = events(P, n, s)
        if c and (
            not c.ok
            and any(v in s for v in ["后", "是否", "可能", "若", "吗", "如果", "计划"])
            or c.ok
            and has(s, "出库 跳过 免检 放行 直接 交付 绕过 不要隔离 已完成")
        ):
            raise AssertionError((n, s, c.why))
print("checks", total)

from scope15 import bounds

for width in [1, 7, 24, 39, 40, 41, 67, 92, 125]:
    for lim in [width - 1, width, width + 1]:
        P = tuple(Point(i + 1, 10000, 10300, 10010 + i * width) for i in range(3))
        for word, expect in [
            ("不到", width < lim),
            ("小于", width < lim),
            ("至多", width <= lim),
            ("不超过", width <= lim),
            ("大于", width > lim),
            ("多于", width > lim),
            ("至少", width >= lim),
            ("不小于", width >= lim),
            ("为", width == lim),
        ]:
            for unit, value in [
                ("微米", lim),
                ("毫米", f"{lim/1000:.3f}"),
                ("厘米", f"{lim/10000:.4f}"),
            ]:
                text = f"第一件与第二件的跨度{word}{value}{unit}"
                assertcheck(bounds(P, text), expect, text)
print("含比较运算", total)
