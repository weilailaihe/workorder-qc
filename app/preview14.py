"""Low-latency evidence preview, isolated from the final decision pipeline.
Reads only the submitted draft and the stored revision; no model, cache or writes.
"""

from ledger14 import Ledger
from language12 import clean
from joint14 import number, scan
from constraint14 import target, take, strip1, numeric
from clauses14 import units, effect, exception, first_pass
from supplement14 import relation
import re, time


def standalone(P, text):
    """Strict single-reading form with no trailing claims or omitted context."""
    s = clean(text).strip("。;")
    group, body = target(P, s.replace("测点", "点").replace("测项", "项"))
    if len(group) != 1:
        return
    left = strip1(strip1(body, "的"), "实测值 实测 读数 初测值 初测 测量值 测得")
    token = number(strip1(left, "为 是 = :"))
    if token and not token[1]:
        return relation("实测读数", s, group, token[0], group[0].x)


def preview(rows, draft):
    start = time.perf_counter()
    if len(draft) != 8 or not all(
        isinstance(x, str) and 0 < len(x) <= 350 for x in draft
    ):
        raise ValueError("需要八段，单段限 350 字")
    result = first_pass(rows)
    P = Ledger(rows).points
    assertions = []
    seen = set()

    def add(item):
        k = (tuple(item["rows"]), item["phrase"], item["operation"])
        if k in seen:
            return
        seen.add(k)
        assertions.append(item)

    for item in scan(P, draft[1]):
        add(item)
    direct = standalone(P, draft[1])
    if direct:
        add(direct)
    text = clean(draft[1]).strip("。;")
    if not any(
        key in text
        for key in (
            "如果",
            "预计",
            "假如",
            "假设",
            "原计划",
            "例如",
            "重测",
            "复测",
            "可能",
            "误写",
            "“",
            "”",
            "?",
        )
    ):
        for _, items in numeric(P, text):
            for item in items:
                add(item)
    cues = []
    for i, text in enumerate(draft, 1):
        if i == 2:
            continue
        for c, guarded in units(clean(text)):
            if guarded:
                continue
            group = exception(P, c)
            if group:
                cues.append(
                    dict(
                        section=i,
                        quote=c,
                        why="、".join(p.key for p in group)
                        + " 触限或越限，需隔离复测。请核实豁免依据。",
                    )
                )
            e = effect(c)
            if e:
                cues.append(dict(section=i, quote=c, why=e[0] + "。请调取对应凭证。"))
    from scope15 import compile_checks

    from relate15 import checks

    signed = compile_checks(P, draft)
    signed.update(checks(P, draft))
    from equations16 import compile_all
    signed.update(compile_all(P,draft))
    notes = [
        dict(
            section=i, quote=draft[i - 1], reason=z.why, match=z.ok, complete=z.complete
        )
        for i, z in signed.items()
        if i == 2 or not z.ok or (i == 3 and z.points)
    ]
    if 2 in signed and signed[2].complete:
        assertions = []
    cues = [
        c
        for c in cues
        if c["section"] not in signed or not signed[c["section"]].complete
    ]
    from indirect16 import obligations
    for k,c in obligations(draft).items():
        if not any(x['section']==k for x in cues):cues.append(c)
    result.update(
        conditions=notes,
        phase="evidencePreview",
        assertions=assertions,
        leads=cues,
        complete=False,
        elapsedMs=round(1000 * (time.perf_counter() - start), 2),
    )
    return result
