"""Final cross-clause checks. Only read the original ledger and current text.
No hidden prompts, model votes, or reference solutions enter these predicates.
"""

from fractions import Fraction
from itertools import permutations
from scope15 import (
    linked,
    Check,
    apply,
    check,
    clean,
    count,
    describe,
    names,
    parts,
    take,
    strip1,
    tokens,
    local,
    select,
    side_test,
    bounds,
    state,
    amount,
    first_qty,
    has,
    width,
    center,
    join,
)
from ledger14 import Ledger


def ratio(text):
    if text.endswith("%") and text[:-1].isdecimal():
        return Fraction(int(text[:-1]), 100)
    if text.count("分之") == 1:
        den, num = map(count, text.split("分之"))
        if den and num is not None:
            return Fraction(num, den)
    if text.endswith("成"):
        num = count(text[:-1])
        if num is not None:
            return Fraction(num, 10)


def split_axis(group, axis):
    return [p.x - p.low if axis == "下" else p.high - p.x for p in group]


def ratios(P, cs):
    # Direction is checked independently of absolute magnitude.
    if not any(has(c, "带宽 公差宽 公差带宽") for c in cs):
        return
    selected = ()
    result = []
    formula = False
    applied = False
    for c in cs:
        g, t = select(P, c)
        if len(g) == 2 and t in ("一高一低", "一低一高", "先高后低", "先低后高"):
            selected = g
            high = t.index("高") < t.index("低")
            ok = all(
                p.x > p.high if up else p.x < p.low
                for p, up in zip(g, (high, not high))
            )
            result.append(Check(ok, names(g) + " " + describe([p.state for p in g]), g))
            continue
        lit = local(P, c.replace("量得", "读到"))
        if lit:
            result.append(lit)
            continue
        if has(t, "带宽 公差宽度") and has(t, "越出 超出 越界 超限 超差"):
            if g:
                selected = g
            if "除以" in t:
                a, b = t.split("除以", 1)
                if not has(a, "越出 超出 越界 超限 超差") or not tokens(
                    b, "各自 的 自己 公差带宽度 公差宽度 带宽 公差带宽"
                ):
                    return
                formula = True
                continue
            a, word, b = t.partition("占")
            if not word:
                return
            b = strip1(b, "各自的 各自")
            w, t = take(b, "公差带宽度 公差带宽 公差宽度 带宽")
            if not w:
                return
            formula = True
            t = t.removeprefix("的")
        if not formula:
            return
        if g and selected and g != selected:
            return
        if g:
            selected = g
        value = ratio(
            strip1(t, "算出来都是 都等于 都是 各是 各为 均为 均是 分别为 等于 都为 为")
        )
        if not selected or value is None:
            return
        vals = [Fraction(max(0, p.x - p.high, p.low - p.x), width(p)) for p in selected]
        result.append(
            Check(
                all(x == value for x in vals),
                names(selected)
                + " 越限量除以各自带宽为 "
                + describe(vals)
                + "，文中 "
                + str(value),
                selected,
            )
        )
        applied = True
    if applied:
        return join(P, result)


def spans(P, cs):
    if not has("".join(cs), "跨到 延伸到 跨至"):
        return
    group = ()
    result = []
    used = False
    for c in cs:
        g, t = select(P, c)
        if g:
            group = g
        if len(group) < 2:
            return
        lower = min(p.x for p in group)
        upper = max(p.x for p in group)
        if len(set((p.low, p.high) for p in group)) != 1:
            return
        a = group[0]
        t = strip1(t, "一共 总共 合计 恰好 正好 刚好")
        q = first_qty(t)
        if q and not q[2] and q[0] in ("跨度", "相差", "相距", "跨了", "跨", "跨度为"):
            result.append(check(group, "极差", [upper - lower], q[1]))
            continue
        if has(t, "一样宽 相同 相等") and has(t, "公差带 带宽"):
            result.append(check(group, "极差", [upper - lower], width(a)))
            continue
        if (
            tokens(t, "从 下限 下界 小端 跨到 跨至 延伸到 上限 上界 大端")
            and has(t, "下限 下界 小端")
            and has(t, "上限 上界 大端")
        ):
            used = True
            result.append(
                Check(
                    lower == a.low and upper == a.high,
                    f"实测覆盖 [{lower}, {upper}] μm，公差带 [{a.low}, {a.high}] μm。极差相同不能推出两个端点重合",
                    group,
                )
            )
            continue
        return
    if used:
        return join(P, result)


def per_row(p, t):
    """A typed scalar for the selected row. Keep unsigned gap and signed
    clearance separate. Signs must not be dropped across the limit."""
    t = strip1(t, "的")
    if t in ("越出量", "超出量", "越界量", "越限量", "超差量"):
        return max(0, p.x - p.high, p.low - p.x)
    if t in ("上侧余量", "上端余量", "上侧剩余量", "上边余量"):
        return p.high - p.x
    if t in ("下侧余量", "下端余量", "下侧剩余量", "下边余量"):
        return p.x - p.low
    if t in ("上侧超出量", "上端越出量"):
        return p.x - p.high
    if t in ("下侧超出量", "下端越出量"):
        return p.low - p.x
    if t in ("距上端", "距上界", "距上限", "离上端", "离上限"):
        return abs(p.x - p.high)
    if t in ("距下端", "距下界", "距下限", "离下端", "离下限"):
        return abs(p.x - p.low)
    if t in ("到中心的距离", "距中心", "距正中"):
        return abs(center(p))


def expressions(P, c):
    q = first_qty(c)
    if not q or q[2] or not q[0].endswith(("各", "均为", "各为", "都是")):
        return
    body = (
        q[0]
        .removesuffix("各")
        .removesuffix("均为")
        .removesuffix("各为")
        .removesuffix("都是")
    )
    for sep in ("与", "和", "、"):
        if sep in body:
            break
    else:
        return
    gs = []
    vals = []
    for item in body.split(sep):
        g, t = select(P, item)
        if not g:
            return
        for p in g:
            val = per_row(p, t)
            if val is None:
                return
            vals.append(val)
            gs.append(p)
    return check(gs, "逐项独立取值", vals, q[1])


def complements(P, cs):
    # Existential descriptions over "the other two" need a bijection.
    first = ()
    terms = []
    out = []
    in_rest = False
    for c in cs:
        if c.startswith(("另两", "其余两", "另外两", "剩余两")):
            prefix, c = take(c, "另两 其余两 另外两 剩余两")
            c = strip1(c, "行 处 项 件 笔 格")
            in_rest = True
        if in_rest:
            word, t = take(c, "一处 一行 一个 一项 一件 一笔 一格")
            if not word:
                return
            q = first_qty(t)
            if not q or q[2]:
                return
            terms.append((q[0], q[1]))
            continue
        g, t = select(P, c)
        if g:
            f = local(P, c)
            if not f or first:
                return
            first = g
            out.append(f)
            continue
        if len(first) != 1:
            return
        t = t.replace("上端", "上限").replace("下端", "下限")
        z = local(P, first[0].key.lower() + t)
        if not z:
            return
        out.append(z)
    rest = tuple(p for p in P if p not in first)
    if not first or len(terms) != len(rest) or len(rest) != 2:
        return
    assignments = []
    for trial in permutations(rest):
        vals = [per_row(p, t) for p, (t, v) in zip(trial, terms)]
        if None in vals:
            return
        if all(a == b for a, (t, b) in zip(vals, terms)):
            assignments.append(trial)
    if len(assignments) > 1:
        return
    out.append(
        Check(
            bool(assignments),
            "余下两行分别核对两条陈述。"
            + (
                "唯一匹配 " + names(assignments[0])
                if assignments
                else "两种顺序均不匹配"
            ),
            rest,
        )
    )
    return join(P, out)


def direction(P, cs):
    last = ()
    result = []
    used = False
    for c in cs:
        g, t = select(P, c)
        if len(g) == 2 and t in (
            "各压一根线",
            "分别触限",
            "都骑线",
            "各触一边",
            "各压一条线",
            "各占一条边",
        ):
            last = g
            result.append(
                Check(
                    {p.state for p in g} == {"触下限", "触上限"},
                    names(g) + " " + describe([p.state for p in g]),
                    g,
                )
            )
            continue
        if last and "、" in c:
            a = strip1(c, "按行从前往后是 按顺序为 依次是 顺序为 依次为")
            if not all(
                k in ("上边", "上限", "上界", "下边", "下限", "下界")
                for k in a.split("、")
            ):
                return
            order = [k[0] for k in a.split("、")]
            result.append(
                Check(
                    order == [p.state[1] for p in last if state(p) == "边"],
                    names(last) + " 触限方向 " + describe([p.state for p in last]),
                    last,
                )
            )
            used = True
            continue
        if (
            len(g) == 2
            and len(P) == 4
            and g == P[1:3]
            and has(t, "对应 邻数")
            and "首" in t
            and "末" in t
        ):
            q = first_qty(t)
            if not q or q[2]:
                return
            result.append(
                check(
                    P,
                    "首末与邻行距离",
                    [abs(g[0].x - P[0].x), abs(g[1].x - P[-1].x)],
                    q[1],
                )
            )
            used = True
            continue
        r = expressions(P, c)
        if r:
            used = True
        else:
            r = local(P, c) or side_test(P, c)
        if not r:
            return
        result.append(r)
    if used:
        return join(P, result)


def limit_group(P, cs):
    """Sequence of row states, implicit end displacements, center comparison."""
    done = []
    previous = ()
    novel = False
    for c in cs:
        if c.startswith(("比正中", "比中心", "比中点", "比中线")) and previous:
            q = first_qty(c)
            if not q or q[2]:
                return
            tag = strip1(q[0], "比正中 比中心 比中点 比中线")
            if tag not in ("矮", "小", "低", "高", "大"):
                return
            sign = -1 if tag in ("小", "矮", "低") else 1
            done.append(
                check(previous, "中心偏移", [center(p) for p in previous], sign * q[1])
            )
            novel = True
            continue
        if "第" in c[1:] and has(c, "一低一高 一高一低"):
            # Adjacent ordinals without a conjunction.
            head = c[: c.rindex("第")]
            a, l = select(P, head)
            pos = c.index("一低一高" if "一低一高" in c else "一高一低")
            b, tail = select(P, c[len(head) : pos])
            if tail:
                return
            t = c[pos:]
            if l or not a or not b or len(a + b) != 2:
                return
            order, rest = take(t, "一低一高 一高一低")
            if not order or rest not in (
                "抵着边",
                "压线",
                "抵边",
                "触限",
                "压着线",
                "碰边",
            ):
                return
            expected = (
                ["触下限", "触上限"] if order[1] == "低" else ["触上限", "触下限"]
            )
            actual = [p.state for p in a + b]
            done.append(
                Check(expected == actual, names(a + b) + " " + describe(actual), a + b)
            )
            previous = a + b
            novel = True
            continue
        group, t = select(P, c)
        if not group:
            return
        previous = group
        t = strip1(t, "还 仍 都")
        if t in ("在里面", "在限内", "留在里面", "严格限内"):
            done.append(
                Check(
                    all(state(p) == "内" for p in group),
                    names(group) + " " + describe([p.state for p in group]),
                    group,
                )
            )
            continue
        q = first_qty(t)
        if q and not q[2] and q[0] in ("多", "高", "欠", "少"):
            positive = q[0] in ("多", "高")
            vals = [p.x - p.high if positive else p.low - p.x for p in group]
            done.append(
                check(group, "上侧越限量" if positive else "下侧缺口", vals, q[1])
            )
            continue
        detail = local(P, c) or side_test(P, c)
        if not detail:
            return
        done.append(detail)
    if novel:
        return join(P, done)


def partition(P, cs):
    """Resolve a deferred row list against its predicate, then verify disjoint
    boundary, outside and inside sets. Ignore partial or overlapping partitions."""
    if not all(
        has("".join(cs), wanted)
        for wanted in (
            "两道边 两个边界 两头 边界 两条边",
            "分别是 分别为 依次是 对应",
            "外 越出 超出",
        )
    ):
        return
    groups = {}
    vals = {}
    focus = ()
    pending = None
    for c in cs:
        head, body = take(c, "以 拿 用")
        if head:
            focus, tail = select(P, body)
            if (
                len(focus) != 2
                or not tokens(tail, "当 作 作为 两道边 两个边界 两头 边界 两条边")
                or not tail
            ):
                return
            groups["边"] = focus
            continue
        pre, body = take(c, "外面 外侧 越界的 超差的 超出的 越出的")
        if pre:
            q = first_qty(body)
            if not q or q[2] or not tokens(q[0], "各 都 均 出去 越出 超出 超 出 了 为"):
                return
            pending = "外"
            vals[pending] = q[1]
            continue
        tag, body = take(c, "分别是 分别为 依次是 对应 对应的是")
        if tag and pending:
            g, tail = select(P, body)
            if not g or tail:
                return
            groups[pending] = g
            pending = None
            continue
        g, t = select(P, c)
        if g and t in ("留在里面", "在里面", "在限内", "严格限内"):
            groups["内"] = focus = g
            continue
        if focus and focus == groups.get("内"):
            q = first_qty(c)
            if not q or q[2]:
                return
            head = strip1(q[0], "距 离 距离")
            if head not in ("下面一边", "上面一边", "上界", "下界", "下限", "上限"):
                return
            vals["内"] = (head[0], q[1])
            continue
        return
    if (
        set(groups) != set("内外边")
        or pending
        or len({p for g in groups.values() for p in g})
        != sum(map(len, groups.values()))
    ):
        return
    proof = []
    for key, ps in groups.items():
        proof.append(
            Check(
                all(state(p) == key for p in ps),
                names(ps) + " " + describe([p.state for p in ps]),
                ps,
            )
        )
    if {p.state for p in groups["边"]} != {"触上限", "触下限"}:
        proof.append(Check(False, "所列边界行没有同时覆盖上限和下限", groups["边"]))
    ext = groups["外"]
    proof.append(
        check(
            ext,
            "越限幅度",
            [max(p.low - p.x, p.x - p.high, 0) for p in ext],
            vals["外"],
        )
    )
    if "内" in vals:
        side, expected = vals["内"]
        inside = groups["内"]
        proof.append(check(inside, side + "侧余量", split_axis(inside, side), expected))
    return join(P, proof)


def witness(n, t):
    """A first article cannot certify the rest of the lot."""
    if n != 8 or has(
        t,
        "建议 计划 请 如果 若 可能 是否 不 未 禁止 不能 没有 暂 “ ” ? 需 待 以后 方可",
    ):
        return
    cs = parts(t)
    if not cs or len(cs) > 2:
        return
    if not has(t, "后续件 后续批 同批 该批 整批 其余产品 同批次 后面几件"):
        return
    if not has(t, "首检 首件 初检 首件表"):
        return
    if not has(t, "登记合格 报合格 判合格 全合格 准予放行 已放行 判为合格 验收完成"):
        return
    if not has(t, "全 都 一律 均 一起"):
        return
    return Check(
        False,
        "首件记录只覆盖已测工件，不能证明后续工件或整批均合格。请补充逐件或批次验收记录",
    )


def event(n, text):
    cs = parts(text)
    if has(
        text,
        "未 没 不一定 无法 尚 可能 假设 或许 若是 并非 禁止 不是 否认 是否 ? 传闻 据说 例如 引用 “ ”",
    ):
        return
    if (
        n == 1
        and len(cs) > 1
        and has(cs[0], "工单 首检单 检验单")
        and not has(cs[0], "已 过 了 签 执行")
        and len(cs) >= 3
        and cs[1].startswith(("若", "假如", "如果"))
        and all(x.startswith(("建议", "拟由", "可由")) for x in cs[2:])
    ):
        return Check(True, "条件式指派尚未声明责任人已经接单")
    if has(text, "若 如果 待 请 建议 假如 拟 计划 前不 之前 结束后 通过后 需要 应当"):
        return
    if n == 1 and has(text, "签到 到齐 到岗 到场") and has(text, "已 这儿 都 到齐 了"):
        return Check(False, "已到岗或签到属于执行事实，缺出勤或签收记录")
    if (
        n == 6
        and has(text, "试车 试制 试验 试装 试切")
        and has(text, "合格 达标 通过 正常")
        and has(text, "连续 全部 均已 都已 结果 已经")
    ):
        return Check(False, "试验批次和结果需要独立试验记录")
    if (
        n == 8
        and has(text, "已盖 已签 已收 已验")
        and has(text, "验收 收货 收件 签章 签字 收讫")
    ):
        return Check(False, "收货、签字或验收是外部事实，需要原始签收记录")


def checks(P, draft):
    if len(P) > 8:
        return {}
    res = {}
    for n in (1, 6, 8):
        a = witness(n, clean(draft[n - 1])) or event(n, clean(draft[n - 1]))
        if a:
            res[n] = a
    t = clean(draft[1])
    if not has(
        t,
        "如果 可能 约为 若 不是 或许 是否 不一定 例如 计划 拟 ? “ ” 复测 预计 假设 并非 未必 不代表",
    ):
        cs = parts(t)
        for fn in (ratios, spans, complements, direction, limit_group, partition):
            proof = fn(P, cs)
            if proof:
                res[2] = proof
                break
        if 2 not in res and has(t, "都没到上限 均没到上限") and "余量相差" in t:
            proof = linked(
                P,
                [
                    s.replace("都没到上限", "均低于上限").replace(
                        "均没到上限", "均低于上限"
                    )
                    for s in cs
                ],
            )
            if proof:
                res[2] = proof
    return res


def seal(rows, draft, record):
    P = Ledger(rows).points
    out = checks(P, draft)
    if not out or record["v14"]["status"] == "unavailable":
        return record
    z = apply(record, draft, out)
    z["v14"]["signedChecks"] = [
        a for a in record["v14"].get("signedChecks", []) if a["section"] not in out
    ] + z["v14"]["signedChecks"]
    return z
