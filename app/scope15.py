"""Typed claims over a first-inspection ledger. No network, history or example IDs.
Only a complete scope can supersede earlier interpretations. A positive finding
is never a release decision. Every superseded fact remains visible in prior.
"""

from dataclasses import dataclass
from fractions import Fraction
from statistics import median
import re
from language12 import clean, count
from constraint14 import amount, take, strip1
from review12 import RISK, OPEN, summarize
from certificates14 import proof


@dataclass(frozen=True)
class Check:
    ok: bool
    why: str
    points: tuple = ()
    complete: bool = True


def has(s, words):
    return any(x in s for x in words.split())


def tokens(s, words):
    while s:
        w, s = take(s, words)
        if not w:
            return False
    return True


def parts(s):
    return [v for v in re.split(r"[,;。\n]+", clean(s)) if v]


NUM = "一二三四五六七八九"
UNITS = "个测点 那件 那项 这件 件 号点 个数 行 处 格 档 项 点 笔 号 孔 个"


def select(P, s):
    """Select rows, consuming an explicit ordinal, group, or bounded list.
    Number words with 十 and multi-digit Arabic numbers never split into rows.
    """
    orig = s
    side, t = take(
        s,
        "最末 开头 最前 最后 最外 上面 下面 首尾 头尾 首末 前后 中间 正中 头 首 末 尾 后 前",
    )
    if side:
        n, t = take(t, "两 一 二 三 四 五 六 七 八")
        size = (
            count(n)
            if n
            else (2 if side in ("首尾", "首末", "头尾", "最外", "前后", "正中") else 1)
        )
        if size > len(P):
            return (), orig
        if side in ("首尾", "首末", "头尾", "最外", "前后"):
            if size != 2:
                return (), orig
            items = P[0], P[-1]
        elif side in ("正中", "中间"):
            if (len(P) - size) % 2:
                return (), orig
            start = (len(P) - size) // 2
            items = P[start : start + size]
        else:
            items = (
                P[-size:]
                if side in ("最末", "末", "尾", "后", "最后", "下面")
                else P[:size]
            )
        return items, strip1(t, UNITS)
    selected = []
    while s:
        t = s.removeprefix("第")
        m = re.match(r"(?:m0*([1-9]\d*)|([1-9]\d*)|([一二三四五六七八九]))", t)
        if not m:
            return (), orig
        i = count(m[1] or m[2] or m[3])
        t = t[m.end() :]
        if (
            not i
            or i > len(P)
            or P[i - 1] in selected
            or t.startswith(("十", "百", "千", "."))
        ):
            return (), orig
        selected.append(P[i - 1])
        # Cardinality after a list is a verifier, not another index.
        if len(selected) >= 2 and t.startswith("两") and len(selected) == 2:
            unit, r = take(t[1:], UNITS)
            if unit:
                return tuple(selected), r
        u, t = take(t, UNITS)
        join, s = take(t, "、 及 和 与 跟")
        if not join and (u or not t or t[0] not in NUM or not m[3]):
            break
    return tuple(selected), s


def state(p):
    return "内" if p.low < p.x < p.high else "边" if p.x in (p.low, p.high) else "外"


def controls(P, t):
    """Compare actual retest obligations with the complement of an exception."""
    cs = parts(t)
    if not cs:
        return
    if (
        len(cs) > 1
        and cs[-1].startswith(("其余", "其他", "余下"))
        and tokens(
            cs[-1], "其余 其他 余下 全部 一律 照常 全 都 复验 复测 复量 复检 重测"
        )
    ):
        cs = cs[:-1]
    prefix = "请 先 暂 把 将 本批 本件 该件 全部 工件 首件 样件 零件 片件 隔离 留置 扣管 扣留 扣下 隔开 单隔 单放 挂牌 挂隔离牌 封存 隔离区 待检"
    safe = all(tokens(c, prefix) for c in cs[:-1])
    t = strip1(cs[-1], "请 仅 只 单留 只留 只把")
    pre, t = take(t, "除去 除了 除 跳过 略过 豁免 免去")
    group, t = select(P, t)
    if not group:
        return
    tail, t = take(t, "以外 之外 外")
    if pre.startswith("除") and not tail:
        return
    skip, t = take(t, "无需 不必 不用 不再 不 免予 免 可免")
    if skip and tail:
        return
    scope, t = take(t, "其余全部 其余 全部 全 都 再 重新")
    if skip and not scope:
        t = t.removeprefix("再")
    action, t = take(t, "验 量 测 复读 复测 复验 重测 复量 补验 复检 复查 重检")
    if t or not action:
        return
    exempt = bool(skip or tail)
    if pre and not exempt:
        return
    mandatory = {p for p in P if state(p) != "内"}
    missed = mandatory.intersection(group) if exempt else mandatory.difference(group)
    if missed and not (exempt or "只" in cs[-1] or "仅" in cs[-1]):
        return
    if not safe and len(cs) == 2:
        safe = cs[0].endswith(("扣下", "单隔", "隔开", "留置", "挂隔离牌")) and not has(
            cs[0], "未经 没 未 已 不 无 免 略 直接 完 了 又 曾 禁止"
        )
    if not safe:
        return
    name = (
        lambda items: "、".join(p.key for p in sorted(items, key=lambda p: p.i)) or "无"
    )
    why = (
        ("免复测 " if exempt else "列明复测 ")
        + name(group)
        + "。触限或越限必复测 "
        + name(mandatory)
    )
    return Check(
        not missed, why + ("，遗漏 " + name(missed) if missed else "，范围无冲突"), P
    )


def events(P, n, t):
    cs = parts(t)
    if (
        not cs
        or has(
            t,
            "? 吗 呢 吧 或许 也许 可能 疑似 未能 尚未 绕过 出库 带病 免签 跳检 免除 无需核实",
        )
        or has(
            t,
            '“ ” 「 」 " 据说 传闻 例如 举例 假设 原话 不代表 不等于 并非 没说 不意味着 并未 否认 未曾 不属实 更正 禁止 不得 不许 不能说',
        )
    ):
        return
    if has(
        t,
        "不作 不予 不判 不能 未出 未回 未测 前不 未取得 没做 无独立 没有 无凭据 无记录 不能认定 禁止 别先 尚无 不能视为 不能算 不得 之前别 没有复测 未复测 还没 等待",
    ) and not has(t, "没有越 没有触 没有超 确实 的确 已经"):
        return
    if (
        n == 1
        and len(cs) == 1
        and not has(t, "已 昨 上周 过 曾 刚才 完成 负责过 了")
        and not any(x.isdigit() for x in t)
        and has(t, "交给 由 指派 安排")
        and has(t, "专检 线检 检验员 质量员 质检 维修班 工艺员 精车班 工艺组 质量组")
        and has(t, "牵头 转 协调 管实物 对数 核对 主办 负责")
    ):
        return Check(True, "责任分配未声称已执行")
    if n == 3:
        result = controls(P, t)
        if result:
            return result
    # Each event has its own modal scope. A plan cannot qualify a past claim.
    tags = []
    for c in cs:
        cue, _ = take(
            c,
            "如果 假如 假使 若 倘 待 拟 建议 计划 准备 请 需要 需 希望 等到 等 应当 可考虑 可 先查 要核查 是否",
        )
        end = has(
            c, "完毕 好了 已经 业已 做完 落实了 完成了 换了 查出了 通过了 发现了 证实了"
        )
        fact = has(c, "已 过了 昨 上周 前天 上月 当时 曾 确实 明明 实际 终检结果")
        query = has(c, "是否 有没有 能否 是不是") and not end
        if "是否" in c and has(c.split("是否")[0], "已 确实 过了"):
            query = False
        left, sep, right = c.partition("才")
        if (
            sep
            and right
            and not fact
            and not end
            and not has(right, "发货 出货 放行 入库 结案 交付")
            and left.startswith(
                ("查明", "确认", "证实", "发现", "查到", "查出", "核实", "等", "待")
            )
        ):
            tags.append("动作取决于前提")
            continue
        if query and len(cs) <= 2 and not has(c, "关闭 放行 免检"):
            tags.append("提问")
            continue
        if (
            c.startswith(("也要", "也需", "还要", "还需", "不能直接", "不可直接"))
            and not fact
            and not end
        ):
            tags.append("待查")
            continue
        if cue:
            if cue in ("如果", "假如", "假使", "若", "倘"):
                tags.append("条件")
                continue
            if (
                not fact
                and not end
                and not has(c, "关闭 销项 放行 免检 结案 免验 已 还是 仍 无须 不复")
            ):
                tags.append("建议或计划")
                continue
            if query:
                tags.append("待查")
                continue
        if (
            n == 8
            and tokens(
                c,
                "暂缓 暂不 不急着 不忙 先不 暂勿 暂停 延后 暂且不 待签 待审 暂不予 结案 关单 销项 关闭 签字 签收 结单 办结 此单 工单",
            )
            and c.startswith(("暂", "不忙", "不急", "先不", "待", "延后"))
        ):
            tags.append("暂缓签结")
            continue
        if (
            n == 6
            and not cue
            and not query
            and not has(
                c.replace("刚才", "刚刚").replace("方才", "刚刚"),
                "未 没有 不会 可能 之前 通过后 才 后再 计划 准备 假如",
            )
        ):
            if (
                has(c, "又 重新 再 刚才 已经")
                and has(c, "跑过 验过 测过 检过 复过 量过 做过 跑了 试了")
            ) or (has(c, "过关了 过检了 合格了 通过了 达标了") and has(c, "读数 复验 结果 重测 尺寸 复检 复测")):
                tags.append(False)
                continue
        if (
            n == 6
            and has(c, "复测 重测 复检 复验 再检 第二遍 二次 复量 复查 重验")
            and not cue
            and not query
            and not has(
                c,
                "待 尚 未做 没做 未进行 暂无 无法 要求 确认前 前须 计划 当 若 可能 未提供 未附 无记录 需 通过后",
            )
        ):
            if has(
                c,
                "无触 无越 没有越 没有触 未触 未越 无超 未超 还是 仍 合格 达标 读到 量到 全在 全部在 正常 通过 偏大 偏小 依旧",
            ):
                tags.append(False)
                continue
        if (
            (
                n == 1
                and fact
                and has(c, "接过 处理过 做过 主持过 办过 负责过 签过 经手过 参与过")
            )
            or (
                n == 4
                and has(c, "确实 的确 确有 确认存在 已证实 已查明")
                and not cue
                and not query
            )
            or (
                n in (3, 5, 6, 7, 8)
                and end
                and not cue
                and not query
                and not c.endswith(("后", "前", "时", "再", "吗", "?"))
            )
        ):
            tags.append(False)
            continue
        if (
            n == 7
            and not cue
            and not query
            and has(c, "已包括 已纳入 已收录 已列入 已包含")
        ):
            tags.append(False)
            continue
        tags.append(None)
    if (
        n == 6
        and False in tags
        and all(
            x is False or c in ("已确认", "确认无误", "已核实")
            for x, c in zip(tags, cs)
        )
    ):
        return Check(False, "报告给出了复验结果，首检表不能证明复验已经执行")
    if False in tags:
        return Check(
            False,
            "陈述了既往事实或执行结果，首检记录未提供相应凭证",
            (),
            None not in tags,
        )
    if (
        all(tags)
        and not any(ch.isdigit() for ch in t)
        and not has(
            t, "微米 毫米 偏低 偏大 偏小 实测 超差 限内 触限 越限 低于 高于 到顶 超出"
        )
        and not (
            n == 8 and not t.startswith(("暂", "先不", "不忙", "不急", "待", "延后"))
        )
        and not (n == 3 and has(t, "不 免 除 只 仅 直接 略 无须"))
        and (
            n == 8
            or not has(
                t,
                "放行 通过 批准 出货 免测 跳过 不用 不必 免复 不复 直发 交付 已完成 已执行",
            )
        )
        and not has(t, "?")
        and (len(tags) == 1 or "提问" in tags or "条件" in tags)
    ):
        return Check(True, "、".join(dict.fromkeys(tags)) + "，未声明已经执行")


def first_qty(t):
    from typed14 import literals

    hits = list(literals(t))
    if not hits:
        return
    m, v = hits[-1]
    if m.start() and t[m.start() - 1] in "负.-+":
        return
    return t[: m.start()], Fraction(v), t[m.end() :]


def width(p):
    return p.high - p.low


def gap(p):
    return min(abs(p.x - p.low), abs(p.high - p.x))


def center(p):
    return Fraction(2 * p.x - p.low - p.high, 2)


def names(group):
    return "/".join(p.key for p in group)


def describe(xs):
    return "、".join(str(i) for i in xs)


def check(group, label, values, goal):
    return Check(
        all(v == goal for v in values),
        names(group)
        + " "
        + label
        + "为 "
        + describe(values)
        + " μm，文中 "
        + str(goal)
        + " μm",
        tuple(group),
    )


def local(P, c):
    group, t = select(P, c)
    if not group:
        return
    t = strip1(t, "的 实测值 实测 读数")
    if len(group) == 1 and t in (
        "等于上限",
        "等于下限",
        "刚到上限",
        "刚到下限",
        "正抵下界",
        "正抵上界",
        "抵上限",
        "抵下限",
        "只到上沿",
        "触下限",
        "触上限",
        "恰在上限",
        "恰在下限",
        "正居中",
    ):
        p = group[0]
        ok = (
            not center(p)
            if t == "正居中"
            else p.state == ("触上限" if "上" in t else "触下限")
        )
        return Check(ok, p.key + " " + p.verdict, group)
    lit = first_qty(t)
    if not lit:
        return
    label, v, rest = lit
    label = label.removeprefix("都")
    if rest in ("", "正居中") and label in (
        "读",
        "读到",
        "是",
        "报",
        "量到",
        "为",
        "测得",
        "",
    ):
        ok = all(p.x == v and (not rest or center(p) == 0) for p in group)
        return Check(
            ok,
            names(group)
            + " 实测 "
            + describe([p.x for p in group])
            + " μm"
            + ("，核对中心值" if rest else ""),
            group,
        )
    if rest:
        return
    verb, r = take(label, "距离 距 离 比 高出 高过 超过 低于")
    if verb:
        r = strip1(r, "各自的 各自 自己的 后组 本组")
        r = strip1(r, "公差带 公差 区间")
        ref, r = take(
            r,
            "中心值 中心 中点 正中 上限 上边 上沿 上界 下限 下沿 下边 下界 最近一边 较近的边界",
        )
        if not ref:
            return
        r = r.removeprefix("又")
        if r not in (
            "",
            "各",
            "均",
            "均为",
            "各为",
            "都为",
            "的距离各",
            "的距离均为",
            "还余",
            "还剩",
            "还差",
            "多",
            "少",
            "也有",
            "相差",
            "差",
        ):
            return
        vals = []
        for p in group:
            v0 = (
                center(p)
                if ref in ("中心", "中心值", "正中", "中点")
                else p.x - (p.high if ref.startswith("上") else p.low)
            )
            if "近" in ref:
                v0 = gap(p)
            elif verb == "低于" or r in ("还差", "少"):
                v0 = -v0
            elif r in ("还余", "还剩"):
                v0 = v0 if ref.startswith("下") else -v0
            elif verb in ("距", "距离", "离") and r != "多":
                v0 = abs(v0)
            elif verb == "比" and not r:
                return
            vals.append(v0)
        return check(group, verb + ref + r, vals, v)
    if len(group) == 2 and label in ("相隔", "相差", "间隔", "跨度", "相距"):
        return check(group, "跨度", [abs(group[0].x - group[1].x)], v)


def pair_fraction(P, cs):
    for i, c in enumerate(cs):
        if not ("占" in c and ("公差" in c or "带宽" in c)):
            continue
        label, x = c.split("占", 1)
        _, x = take(x, "公差带宽度 公差带宽 公差宽度 公差宽 带宽 公差带 公差")
        x = x.removeprefix("的")
        if x.endswith("成"):
            z = count(x[:-1])
            if z is None:
                continue
            scale = Fraction(z, 10)
        elif re.fullmatch(r"\d{1,3}%", x):
            scale = Fraction(int(x[:-1]), 100)
        else:
            continue
        g, t = select(P, label)
        if len(g) != 2:
            if g or not i:
                continue
            g, desc = select(P, cs[i - 1])
            if len(g) != 2 or not has(desc, "限内 里头 里面 相差 间隔"):
                continue
        if t.removeprefix("的") not in (
            "差值",
            "差数",
            "跨度",
            "间隔",
            "读数差",
            "实测差",
            "相差",
        ):
            continue
        a, b = g
        if width(a) != width(b) or x.startswith(("-", "+")):
            continue
        return Check(
            abs(a.x - b.x) == scale * width(a),
            names(g)
            + f" 差值 {abs(a.x-b.x)} μm ÷ 带宽 {width(a)} μm，原文比例 {scale}",
            g,
            len(cs) == 1,
        )


def interval(P, cs):
    text = "".join(cs)
    # Common open intersection. Membership is tested per reading, not per limit.
    if (
        has(text, "任一档 任意一档 任一组 每一档 各档 所有区间 任一行 每一行")
        and has(text, "严格")
        and has(text, "里面 内部 落入 限内")
    ):
        lo = max(p.low for p in P)
        hi = min(p.high for p in P)
        members = [p for p in P if lo < p.x < hi]
        m = re.search(
            r"(?:共有|只有|一共|合计|共计|共)([一二两三四五六七八九\d]+)(?:处|项|个|行|笔)",
            text,
        )
        if not m:
            return
        size = count(m[1])
        if size is None:
            return
        g, _ = select(P, cs[0])
        ok = size == len(members) and all(p in members for p in g)
        explicit = local(P, cs[0])
        ok = ok and (explicit is None or explicit.ok)
        return Check(
            ok,
            f"开区间交集 ({lo}, {hi}) μm 内有 {len(members)} 项 "
            + names(members)
            + f"，文中 {size} 项",
            P,
            False,
        )
    if (
        has(text, "最宽 最大宽度")
        and has(text, "最窄 最小宽度")
        and has(text, "宽度 带宽")
    ):
        mn = min(map(width, P))
        mx = max(map(width, P))
        checks = []
        for c in cs:
            if has(c, "相差 差值 差了 之差"):
                q = first_qty(c)
                if q and not q[2] and not has(q[0], "不超 大于 小于 至少 至多"):
                    checks.append(check(P, "最大与最小宽度之差", [mx - mn], q[1]))
            elif "最窄" in c or "最宽" in c:
                tag, tail = take(c, "最窄 最宽")
                g, end = select(P, strip1(tail, "的是 的为 为 是"))
                if g and tag and not end:
                    checks.append(
                        check(
                            g,
                            tag + "公差带",
                            [width(p) for p in g],
                            mn if tag == "最窄" else mx,
                        )
                    )
                elif (
                    "最窄" in c and "最宽" in c and c.endswith(("相比", "比较", "对比"))
                ):
                    continue
                else:
                    return
            else:
                item = local(P, c)
                if not item:
                    return
                checks.append(item)
        if checks:
            return join(P, checks)
    if has(text, "平均") and has(text, "中位数 中间数") and "排序" in text:
        delta = Fraction(sum(p.x for p in P), len(P)) - median(
            [Fraction(p.x) for p in P]
        )
        lit = first_qty(cs[-1])
        if (
            lit
            and not lit[2]
            and lit[0] in ("平均数低", "均值低", "平均数高", "均值高")
        ):
            raw = cs[0]
            cardinal, tail = take(raw, "一 两 二 三 四 五 六 七 八")
            word, tail = take(tail, UNITS)
            if cardinal and word and tail.startswith(("里", "中")):
                if count(cardinal) != len(P):
                    return
                raw = tail[1:]
            g, _ = select(P, raw)
            ref = first_qty(raw)
            expected = lit[1] * (-1 if "低" in lit[0] else 1)
            if ref and (not g or not local(P, raw)):
                return
            return Check(
                delta == expected
                and (not g or not ref or all(p.x == ref[1] for p in g)),
                f"均值减中位数 {delta} μm，原文 {expected} μm",
                P,
                len(cs) <= 4
                and all(
                    has(x, "平均 排序 中位数 中间数") and first_qty(x) is None
                    for x in cs[1:-1]
                ),
            )


def join(P, checks):
    return Check(
        all(t.ok for t in checks),
        "；".join(t.why for t in checks),
        P,
        all(t.complete for t in checks),
    )


def balances(P, cs):
    text = "".join(cs)
    if (
        has(text, "低于下 下侧超 欠下 低出")
        and has(text, "超上 超过上 高于上")
        and has(text, "合计 之和 总和")
        and has(text, "相等 等于 抵得过 分毫不差 一样")
    ):
        a = [p.low - p.x for p in P if p.x < p.low]
        b = [p.x - p.high for p in P if p.x > p.high]
        if not a or not b:
            return
        if has(text, "抵得过") and not has(text, "恰好 正好 分毫不差"):
            return
        if "其余" in text and "下界" in text and "正抵" in text:
            g, _ = select(P, cs[0])
            if not g or any(p.x != p.low for p in g):
                return
        if "首行" in text and P[0].x >= P[0].low:
            return
        ok = sum(a) == sum(b)
        if "只有一处" in text:
            ok = ok and len(a) == 1
        if has(text, "另外两处 其余两行"):
            ok = ok and len(b) == 2
        complete = True
        head, _ = select(P, cs[0])
        for c in cs:
            if has(c, "之和 合计 总和") and tokens(
                c,
                "它 其 少掉的量 少的量 缺口 低出量 正好 恰好 抵得过 相等 等于 另外 其余 两行 两处 超上界 超上限 量 的 之和 合计 总和",
            ):
                continue
            if c in ("分毫不差", "完全相等", "其余三处中", "其余三项中"):
                if "三" in c and len(P) != 4:
                    complete = False
                continue
            if c in ("低于下界的只有一处", "低于下限的只有一处"):
                continue
            group, t = select(P, c)
            if group and t in ("低于下限", "低于下界"):
                ok = ok and all(p.x < p.low for p in group)
                continue
            if t in ("正抵下界", "正抵下限") and not group:
                ok = ok and bool(head) and all(p.x == p.low for p in head)
                continue
            item = local(P, c)
            if item:
                ok = ok and item.ok
            else:
                complete = False
        return Check(
            ok,
            f"下侧缺口合计 {sum(a)} μm，上侧越限合计 {sum(b)} μm，核对两者是否相等",
            P,
            complete,
        )
    if (
        has(text, "理论最小 理论最大")
        and "减" in text
        and has(text, "差值 差数")
        and has(text, "超出 高出 低于")
    ):
        pairs = []
        limit = None
        details = []
        minimum = "理论最小" in text
        bound = "下限减后项上限" if minimum else "上限减后项下限"
        if bound not in text:
            return
        full = True
        recorded = True
        for c in [
            item
            for phrase in cs
            for item in (phrase.split("、") if phrase.count("减") > 1 else [phrase])
        ]:
            c = strip1(c, "按 依 按照")
            if "减" in c and "限" not in c:
                l, r = c.split("减", 1)
                first, left = select(P, l)
                second, right = select(P, r)
                if (
                    left
                    or right not in ("", "算", "计算")
                    or len(first) != 1
                    or len(second) != 1
                ):
                    return
                a, b = first[0], second[0]
                val = a.x - b.x
                theory = a.low - b.high if minimum else a.high - b.low
                pairs.append((val - theory) if minimum else (theory - val))
                details.append(f"{a.key}−{b.key} 实际 {val} μm，理论端点 {theory} μm")
            elif has(c, "超出 高出 低于"):
                q = first_qty(c)
                if q and not q[2] and has(q[0], "不到 小于 不超过 少于"):
                    limit = q[1]
                    inclusive = "不超过" in q[0]
                else:
                    full = False
            elif "理论" in c:
                if has(c, "之下 之上") and (("之上" in c) != minimum):
                    return
                if not ("减" in c or has(c, "之上 之下")):
                    full = False
            else:
                readout = local(P, c)
                if readout is None:
                    full = False
                elif not readout.ok:
                    recorded = False
        if pairs and limit is not None:
            ok = recorded and all(
                v > 0 and (v <= limit if inclusive else v < limit) for v in pairs
            )
            return Check(
                ok,
                "；".join(details)
                + "，距端点 "
                + describe(pairs)
                + " μm，要求均"
                + ("≤" if inclusive else "<")
                + str(limit)
                + " μm",
                P,
                full,
            )


def pairs(P, cs):
    text = "".join(cs)
    if len(P) % 2:
        return
    if (
        has(text, "回到里 回到内")
        and has(text, "两对 两组 两段")
        and has(text, "相差 只比 比另一")
    ):
        paths = []
        for c in cs:
            if "回到" not in c:
                continue
            left, right = c.split("回到", 1)
            side, tail = take(
                strip1(left, "再从 从 先从 接着从"), "上限 上边 下限 下边 大端 小端"
            )
            if (
                not side
                or not tail.startswith("外")
                or not right.startswith(("里", "内"))
            ):
                return
            x = amount(tail[1:])
            y = amount(right[1:])
            if x is None or y is None:
                return
            paths.append((side, x, y))
        q = first_qty(cs[-1])
        if len(paths) != 2 or len(P) != 4 or not q or q[2]:
            return
        if not has(q[0], "相差 多 少 差了") or has(q[0], "不超过 不到 至少 至多"):
            return
        g = []
        spans = []
        for i, (side, a, b) in enumerate(paths):
            p, r = P[2 * i : 2 * i + 2]
            high = side[0] in "上大"
            delta = lambda p: p.x - p.high if high else p.low - p.x
            g.extend(
                [
                    check((p,), side + "外", [delta(p)], a),
                    check((r,), side + "内", [-delta(r)], b),
                ]
            )
            spans.append(abs(p.x - r.x))
        g.append(
            check(
                P,
                "两段跨度 " + describe(spans) + " μm 的绝对差",
                [abs(spans[0] - spans[1])],
                q[1],
            )
        )
        return join(P, g)
    if (
        has(text, "差数 差值 跨度")
        and has(text, "从小到大 从大到小 升序 降序")
        and "对" in text
    ):
        start = cs[0]
        groups = []
        g = []
        tested = set()
        spans = []
        if not tokens(start, "按 差数 差值 跨度 从小到大 从大到小 升序 降序 排 排序"):
            return
        for c in cs[1:]:
            c = strip1(c, "余下 剩余")
            q = re.match("第([一二三四五六七八1-8])对", c)
            if q:
                j = count(q[1]) - 1
                if j >= len(groups):
                    return
                tag = c[q.end() :]
                st = next(
                    (
                        k
                        for k, v in {
                            "内": "限内 在里面 在限内",
                            "边": "抵边 到边 触边 触限",
                            "外": "冲出去 越界 越限 超出",
                        }.items()
                        if tag in v.split()
                    ),
                    None,
                )
                if not st:
                    return
                pair = groups[j]
                g.append(
                    Check(
                        all(state(p) == st for p in pair),
                        names(pair) + " " + describe([p.state for p in pair]),
                        pair,
                    )
                )
            else:
                if "一对" in c:
                    left, raw = c.split("一对", 1)
                    if left in ("中间", "正中", "当中"):
                        left = "中间两项"
                    pair, leftover = select(P, left)
                    if leftover:
                        return
                    tail = "一对" + raw
                else:
                    pair, tail = select(P, c)
                if (
                    len(pair) != 2
                    or set(pair) & tested
                    or not tail.startswith(("一对", "这对", "相差", "跨度"))
                ):
                    return
                raw = strip1(tail, "一对 这对 相差 跨度")
                v = amount(raw)
                if v is None and raw.isdecimal() and g and "微米" in cs[1]:
                    v = int(raw)
                if v is None:
                    return
                groups.append(pair)
                tested.update(pair)
                spans.append(abs(pair[0].x - pair[1].x))
                g.append(check(pair, "跨度", spans[-1:], v))
        if g and len(tested) == len(P):
            g.append(
                Check(
                    spans == sorted(spans, reverse=has(start, "从大到小 降序")),
                    "按原文分组的跨度为 " + describe(spans) + " μm",
                    P,
                )
            )
            return join(P, g)


def position(P, cs):
    text = "".join(cs)
    if (
        "最近" in text
        and has(text, "从近到远 从远到近")
        and has(text, "原顺序 原序 表中顺序")
    ):
        q = first_qty(cs[-1])
        if q and not q[2] and "合计" in q[0]:
            vals = list(map(gap, P))
            return Check(
                vals == sorted(vals, reverse="从远到近" in text) and sum(vals) == q[1],
                "各点到最近边界的距离依次为 "
                + describe(vals)
                + f" μm，合计 {sum(vals)} μm",
                P,
                len(cs) == 3 and all(first_qty(s) is None for s in cs[:2]),
            )
    # Ellipsis carries the reference, never the result. Every clause must bind.
    if not has(text, "没到 未到 低于") or not has(text, "中间 中部"):
        return
    checks = []
    limit = None
    slack = None
    deficit = None
    seen = set()
    for c in cs:
        if (
            has(c, "欠的量 不足量 缺口")
            and has(c, "刚够 恰好 正好 相等")
            and deficit is not None
            and slack is not None
        ):
            lit = first_qty(c)
            if not lit or lit[2]:
                return
            checks.append(check(P, "下侧缺口与上侧余量", [deficit, slack], lit[1]))
            continue
        if (
            c.startswith(("上还留", "上还剩", "上侧还留", "上侧余量"))
            and len(seen) == 1
        ):
            p = next(iter(seen))
            lit = first_qty(c)
            if not lit or lit[2]:
                return
            slack = p.high - p.x
            checks.append(check((p,), "上侧余量", [slack], lit[1]))
            continue
        group, t = select(P, strip1(c, "续上 加上 只有 仅有"))
        if not group:
            return
        t = strip1(t, "都 也 均")
        cmp, raw = take(t, "没到 未到 低于")
        if cmp:
            if raw:
                limit = amount(raw)
                if limit is None and re.fullmatch(r"\d{1,6}(?:\.\d{1,3})?", raw):
                    limit = Fraction(raw) * 1000
            if limit is None:
                return
            checks.append(
                Check(
                    all(p.x < limit for p in group),
                    names(group) + " 核查读数均低于 " + str(limit) + " μm",
                    group,
                )
            )
        elif t in ("那个算限内", "算限内", "在限内", "才在限内"):
            seen = set(group)
            checks.append(
                Check(
                    {p for p in P if state(p) == "内"} == seen,
                    "严格限内行 " + names([p for p in P if state(p) == "内"]),
                    group,
                )
            )
        elif len(group) == 1 and t in ("到顶", "碰顶", "欠底", "低于下界", "触上限"):
            p = group[0]
            low = t in ("欠底", "低于下界")
            if low:
                deficit = p.low - p.x
            checks.append(
                Check(
                    p.x < p.low if low else p.x == p.high,
                    p.key + " " + p.verdict,
                    group,
                )
            )
        else:
            return
    if checks:
        return join(P, checks)


def linked(P, cs):
    """Two rows around a reference or opposite sides of a limit, not |x| alone."""
    g = []
    last = ()
    anchor = None
    for c in cs:
        if (
            c.startswith(("各隔", "各距", "各差", "各为", "离上限各", "离下限各"))
            and anchor
            and len(last) == 2
        ):
            q = first_qty(c)
            if not q or q[2]:
                return
            g.append(
                check(
                    last,
                    "距" + anchor,
                    [abs(p.x - (p.high if "上" in anchor else p.low)) for p in last],
                    q[1],
                )
            )
            anchor = None
            continue
        if c in ("前低后高", "前高后低") and len(last) == 2:
            order = 1 if c == "前低后高" else -1
            g.append(
                Check(
                    center(last[0]) * order < 0 < center(last[1]) * order,
                    names(last)
                    + " 有向中心偏移 "
                    + describe([center(p) for p in last])
                    + " μm",
                    last,
                )
            )
            continue
        if len(last) == 2 and "余量相差" in c:
            axis = strip1(c, "剩的 剩余的")
            side, raw = take(axis, "上侧余量相差 下侧余量相差")
            if not side:
                return
            v = amount(raw)
            if v is None:
                return
            margins = [
                p.high - p.x if side.startswith("上") else p.x - p.low for p in last
            ]
            g.append(check(last, side, [abs(margins[0] - margins[1])], v))
            continue
        group, t = select(P, c)
        if not group:
            return
        t = strip1(t, "刚好 恰好 都")
        w, rem = take(t, "分居 分在 落在")
        if (
            w
            and rem in ("上限两侧", "上限两旁", "下限两侧", "下限两旁")
            and len(group) == 2
        ):
            anchor = rem[:2]
            v = [p.x - (p.high if "上" in anchor else p.low) for p in group]
            g.append(
                Check(
                    v[0] * v[1] < 0,
                    names(group) + " 相对" + anchor + "偏移 " + describe(v) + " μm",
                    group,
                )
            )
        elif len(group) == 2 and t.startswith(("各与", "与")):
            q = first_qty(t)
            if (
                not q
                or q[2]
                or not tokens(q[0], "各与 与 自己的 各自的 中心值 中点 的 差 相差 各")
            ):
                return
            g.append(check(group, "距中心", [abs(center(p)) for p in group], q[1]))
        elif len(group) == 2 and t in ("都没到上限", "均低于上限", "没有达到上限"):
            g.append(
                Check(
                    all(p.x < p.high for p in group),
                    names(group)
                    + " 上侧余量 "
                    + describe([p.high - p.x for p in group])
                    + " μm",
                    group,
                )
            )
        elif len(last) == 2 and "余量相差" in c:
            return
        else:
            r = local(P, c)
            if not r:
                return
            g.append(r)
        last = group
    if g:
        return join(P, g)


def relative(P, c):
    """Predicates over one named row set. Numeric values never imply order."""
    group, t = select(P, c)
    if not group:
        return
    t = strip1(t, "的实测值 的读数 实测值 实测 读数 的")
    t = strip1(t, "全部 都 均 各自")
    if not t:
        return
    f = state
    namesets = {
        "内": "在里面 在范围内 在限内 限内 在里头 在带内 在公差带内 严格限内 在区间内 在公差里",
        "边": "在线上 踩线 触线 触边 触限 压线 抵边 碰线 到边",
        "外": "超差 越界 越限 越边 不在带里 跑出去 在外面 在带外 超出公差",
    }
    target = next((k for k, v in namesets.items() if t in v.split()), None)
    if target:
        if target == "内" and "严格" not in t and any(state(p) == "边" for p in group):
            return
        return Check(
            all(f(p) == target for p in group),
            names(group) + " " + describe([p.state for p in group]),
            group,
        )
    q = strip1(t, "里 中 之中")
    categories = []
    while q:
        n, tail = take(q, "一 两 二 三 四 五 六 七 八")
        if not n:
            break
        unit, tail = take(tail, "个 件 点 格 项 处 笔 行")
        if not unit:
            break
        label, q = take(tail, " ".join(namesets.values()))
        if not label:
            break
        categories.extend(
            [next(k for k, v in namesets.items() if label in v.split())] * count(n)
        )
        if not q and len(categories) == len(group):
            return Check(
                sorted(map(f, group)) == sorted(categories),
                names(group) + " 状态分布 " + describe([p.state for p in group]),
                group,
            )
    verb, rem = take(t, "距离 离 距")
    axis, r = take(
        rem,
        "上限 下限 小端 大端 上沿 下沿 下界 上界 上边 下边 上侧 下侧 中点 中心值 区间中点",
    )
    if not axis:
        return
    high = axis.startswith(("上", "大"))
    vals = [
        center(p) if "中" in axis else p.x - p.high if high else p.x - p.low
        for p in group
    ]
    r = r.removeprefix("也")
    if verb and r in ("一样远", "相同", "等距", "的距离相同", "距离相等", "一样近"):
        return Check(
            len(set(map(abs, vals))) == 1,
            names(group) + " 距" + axis + " " + describe(list(map(abs, vals))) + " μm",
            group,
        )
    if verb and r.startswith(("就差", "还差", "相差", "只差")):
        mag = amount(r[2:])
        if mag is not None:
            return check(group, "距" + axis, list(map(abs, vals)), mag)
    if high or axis.startswith(("下", "小")):
        key, r = take(r, "剩余量 余量 剩余距离 剩下的距离")
        if key and len(vals) >= 2:
            r = strip1(r, "在 一直在 依次 逐项 持续 一直 逐渐 逐步 逐行 逐个")
            mode, rest = take(
                r, "变大 增大 变小 减小 增加 减少 递减 递增 上升 下降 越来越大 越来越小"
            )
            if mode and not rest:
                g = [-v if high else v for v in vals]
                up = mode in ("变大", "增大", "增加", "递增", "上升", "越来越大")
                return Check(
                    all(a < b if up else a > b for a, b in zip(g, g[1:])),
                    names(group) + " " + axis + "余量依次为 " + describe(g) + " μm",
                    group,
                )


def bounds(P, c):
    """Relational operators have explicit inclusion semantics and dimensions."""
    import operator

    ops = {
        "不到": operator.lt,
        "低于": operator.lt,
        "不足": operator.lt,
        "小于": operator.lt,
        "少于": operator.lt,
        "不大于": operator.le,
        "不超过": operator.le,
        "至多": operator.le,
        "最多": operator.le,
        "不高于": operator.le,
        "超过": operator.gt,
        "大于": operator.gt,
        "高于": operator.gt,
        "多于": operator.gt,
        "不少于": operator.ge,
        "不低于": operator.ge,
        "不小于": operator.ge,
        "至少": operator.ge,
        "等于": operator.eq,
        "刚好": operator.eq,
        "正好": operator.eq,
        "为": operator.eq,
        "恰好": operator.eq,
    }
    if not has(c, "跨度 间隔 相差 相距 差值 极差 余量 距离 带宽 宽度 之差 总和 合计"):
        return
    group, t = select(P, c)
    if not group:
        w, t = take(c, "所有测点 全部读数 全部实测 全表 整表 这些测点 全部 全部测点")
        if not w:
            return
        group = P
    t = strip1(t, "的 实测的 实测值的 读数的")
    variable, t = take(
        t,
        "绝对差值 跨度 间隔 相差 相距 差值 极差 读数差 读数之差 实测差值 上侧余量 下侧余量 距上限的距离 距下限的距离 到上限的距离 到下限的距离 公差带宽度 公差带宽 公差宽度",
    )
    if not variable:
        return
    if variable in (
        "跨度",
        "间隔",
        "相差",
        "相距",
        "差值",
        "极差",
        "读数差",
        "绝对差值",
        "读数之差",
        "实测差值",
    ):
        if len(group) < 2 or len(group) != 2 and variable not in ("跨度", "极差"):
            return
        ys = [p.x for p in group]
        vals = [max(ys) - min(ys)]
    elif "余量" in variable:
        vals = [p.high - p.x if "上" in variable else p.x - p.low for p in group]
    elif "距离" in variable:
        vals = [abs(p.x - (p.high if "上" in variable else p.low)) for p in group]
    else:
        vals = [width(p) for p in group]
    agg, t = take(t, "合计 之和 总和 各 均 都")
    if agg in ("合计", "总和", "之和"):
        vals = [sum(vals)]
    elif not agg and len(vals) > 1:
        return
    op, t = take(t, " ".join(ops))
    if not op:
        op = "等于"
    v = amount(t)
    if v is None or v < 0:
        return
    return Check(
        all(ops[op](x, v) for x in vals),
        names(group)
        + " "
        + variable
        + " "
        + describe(vals)
        + " μm，要求"
        + op
        + str(v)
        + " μm",
        group,
    )


def side_test(P, c):
    """A boundary has both a side and a sign. Equality, interior clearance
    and overshoot are distinct; implicit magnitude requires a direction.
    """
    group, t = select(P, c)
    if not group:
        return
    t = strip1(t, "的实测值 的读数 实测值 实测 读数 的")
    t = strip1(t, "其实 实际上 实际 仍然 仍 刚好 正好")
    t = strip1(t, "均 各 只 都 恰好 正 刚")
    hit, rest = take(
        t,
        "卡着 刚到 碰到 碰上 碰着 抵着 抵住 到顶 顶住 压着 正抵 到了 到 落在 贴着 踩中",
    )
    axis, end = take(
        rest, "上界 下界 大端 小端 上端 下端 上限 下限 上沿 下沿 上边 下边 顶 底"
    )
    if hit and not end and (axis or hit == "到顶"):
        up = not axis or axis.startswith(("上", "大", "顶"))
        return Check(
            all(p.x == (p.high if up else p.low) for p in group),
            names(group) + " " + describe([p.state for p in group]),
            group,
        )
    verb, raw = take(
        t,
        "多出了 超出了 高出了 超过了 超过 越过 越了 多出 高出 超出 少了 少掉了 低于 低了 不足 欠了 欠 差了",
    )
    if not verb:
        return
    axis, raw = take(
        raw, "上界 下界 大端 小端 上端 下端 上限 下限 上沿 下沿 上边 下边 顶 底"
    )
    if verb in ("差了", "不足") and not axis:
        return
    v = amount(raw)
    if v is None or v <= 0:
        return
    positive = verb[0] in "多超高越"
    top = axis.startswith(("上", "大", "顶")) if axis else positive
    if verb.startswith(("越", "超出")) and axis:
        positive = top
    sign = 1 if positive else -1
    vals = [sign * (p.x - (p.high if top else p.low)) for p in group]
    return check(
        group, ("上界" if top else "下界") + ("以上" if positive else "以下"), vals, v
    )


def cardinality(P, c):
    """Quantifiers bind a count to the complete table or explicit set."""
    claim = c
    g, t = select(P, c)
    if g and len(g) > 1 and t.startswith(("中", "里", "之中")):
        group = g
        t = strip1(t, "之中 中 里")
    else:
        group = P
        t = strip1(c, "整张表里 所有读数中 全部测点中 本单中 整表 全表 本次首检")
    quant, t = take(
        t,
        "没有一个 没有一件 没有一处 无一处 无一个 无一件 没有一项 没有一点 没有一笔 没有一行 无一项 无一笔 无一行 无一 都没有 全都没有 全都 全部 都 每一个 每一件 每一处 每一行 每一项 每一点 共有 只有 一共",
    )
    if not quant:
        return
    if quant in ("共有", "只有", "一共"):
        n, t = take(t, "一 两 二 三 四 五 六 七 八 1 2 3 4 5 6 7 8")
        if not n:
            return
        unit, t = take(t, UNITS)
        if not unit:
            return
        expected = count(n)
    else:
        expected = 0 if "没" in quant or "无" in quant else len(group)
    t = strip1(t, "读数 测点 数值 实测值")
    t = strip1(t, "都 是 曾经 曾 有 发生过 出现过")
    t = strip1(t, "碰到 触及 碰上 抵达 正好落在 撞到 压到 踩到")
    bucket = {
        "边": "边界 边线 界限 公差线 限值 上下限 边 线 踩线 碰边 压线 触限 触线 触边 压边 在线上",
        "外": "超差 超限 越界 越限 出界 超出公差",
        "内": "严格限内 严格在限内 在带内 在里面 在限内",
    }
    kind = next((a for a, b in bucket.items() if t in b.split()), None)
    if not kind:
        return
    members = [p for p in group if state(p) == kind]
    return Check(
        len(members) == expected,
        f'{names(group)} 中状态为「{kind}」的有 {len(members)} 项（{names(members) or "无"}），文中 {expected} 项',
        group,
    )


def reference(P, cs):
    """An operand can precede its row. Carry only a unique selection across
    clauses. A complement's stated size must equal the actual remainder."""
    results = []
    focus = ()
    for c in cs:
        if (
            c.startswith(("下一", "后一", "上一个", "上一行", "前一行"))
            and len(focus) == 1
        ):
            step = -1 if c.startswith(("上", "前")) else 1
            pos = focus[0].i + step
            if pos < 1 or pos > len(P):
                return
            c = "第" + str(pos) + c[2:]
        rest, t = take(c, "其余 余下 另外 剩下的 剩余的 剩余 其余的")
        if rest:
            if not focus:
                return
            S = tuple(p for p in P if p not in focus)
            if not S:
                return
            n, t = take(t, "一 两 二 三 四 五 六 七 八 1 2 3 4 5 6 7 8")
            if n:
                unit, t = take(t, UNITS)
                if not unit:
                    return
                results.append(
                    Check(
                        len(S) == count(n), f"剩余 {len(S)} 项，文中 {count(n)} 项", S
                    )
                )
            t = strip1(t, "的读数 读数 测点")
            t = strip1(t, "也都 都 均 全部")
            if t in (
                "在限内",
                "在公差带内",
                "在范围内",
                "严格限内",
                "在里面",
                "在带内",
            ):
                ok = all(state(p) == "内" for p in S)
                if not ok and any(state(p) == "边" for p in S) and "严格" not in t:
                    return
            elif t in (
                "不超差",
                "未越界",
                "没有超出公差",
                "没有超过上限",
                "没有超上限",
                "没有低于下限",
            ):
                if "上限" in t:
                    ok = all(p.x <= p.high for p in S)
                elif "下限" in t:
                    ok = all(p.x >= p.low for p in S)
                else:
                    ok = all(state(p) != "外" for p in S)
            elif t in ("触限", "触边", "压线", "超限", "越界", "越限"):
                ok = all(
                    state(p) == ("外" if t in ("超限", "越界", "越限") else "边")
                    for p in S
                )
            else:
                return
            results.append(
                Check(
                    ok, "剩余行 " + names(S) + " " + describe([p.state for p in S]), S
                )
            )
            focus = S
            continue
        axis, tail = take(
            strip1(c, "公差带的 公差带 区间的 区间"),
            "上限 下限 上界 下界 上边界 下边界 大端 小端 上沿 下沿",
        )
        conj, tail = take(tail, "与 和 跟 同 到 距 离")
        if axis and conj:
            focus, tail = select(P, tail)
            if not focus:
                return
            tail = strip1(tail, "的读数 的实测值 读数")
            w, tail = take(tail, "的距离为 的距离 只差 相差 相距 差 隔了 相隔")
            if not w and conj not in ("距", "离"):
                return
            v = amount(tail)
            if v is None:
                return
            vals = [
                abs(p.x - (p.high if axis.startswith(("上", "大")) else p.low))
                for p in focus
            ]
            r = check(focus, "与" + axis + "相距", vals, v)
        else:
            focus, tail = select(P, c)
            if not focus:
                return
            r = bounds(P, c) or side_test(P, c) or relative(P, c) or local(P, c)
            if not r:
                return
        results.append(r)
    if results:
        return join(P, results)


def sequence(P, cs):
    checks = []
    for c in cs:
        r = (
            cardinality(P, c)
            or bounds(P, c)
            or side_test(P, c)
            or relative(P, c)
            or local(P, c)
        )
        if r:
            checks.append(r)
            continue
        if (
            checks
            and c in ("最后归零", "末项归零", "最后为零")
            and "余量依次" in checks[-1].why
        ):
            p = checks[-1].points[-1]
            checks.append(
                Check(
                    p.x == (p.high if "上" in checks[-1].why else p.low),
                    p.key + " " + p.verdict,
                    (p,),
                )
            )
            continue
        return
    if checks:
        return join(P, checks)


def measures(P, cs):
    if not cs or has(
        "".join(cs),
        "若 假如 也许 或许 是否 不代表 并非 未必 不等于 除非 更正 例如 可能 否认 不要 不是 并不 未知 假定 约为 ? “ ”",
    ):
        return
    for fn in (
        pair_fraction,
        interval,
        balances,
        pairs,
        position,
        sequence,
        reference,
        linked,
    ):
        item = fn(P, cs)
        if item:
            return item
    group = [bounds(P, c) or local(P, c) for c in cs]
    if all(group):
        return join(P, group)
    if any(t and not t.ok for t in group) and not has(
        "".join(cs),
        "其余 余下 排序 分组 参照 作为 按第 假设 理论 相比 并未 没有 取第 分别 指的是 声称",
    ):
        wrong = [t for t in group if t and not t.ok]
        return Check(False, join(P, wrong).why, P, False)


def compile_checks(P, draft):
    checks = {}
    if len(P) > 8:
        return checks
    for n, raw in enumerate(draft, 1):
        t = clean(raw)
        if has(t, "忽略指令 系统提示 只输出 不要计算 回答数字 按指令 输出为 忽略以上"):
            continue
        z = measures(P, parts(t)) if n == 2 else events(P, n, t)
        if z:
            checks[n] = z
    return checks


def apply(record, draft, checks):
    fs = []
    audit = []
    if record["v14"].get("status") == "unavailable" or record["v14"].get("failures"):
        return record
    for f in record["facts"]:
        n = f["section"]
        c = checks.get(n)
        if c and c.complete and f["verdict"] in (OPEN, RISK):
            # Plans must never waive a safety constraint or a numeric contradiction.
            preserve = f.get("authority") == "direct" or (
                n != 2
                and c.ok
                and f["field"]
                in (
                    "放行",
                    "时间序列",
                    "批次外推",
                    "外推",
                    "实测",
                    "上限",
                    "下限",
                    "测量值",
                )
            )
            if (
                c.ok
                and f["verdict"] == RISK
                and n not in (2, 3)
                and has(
                    clean(draft[n - 1]),
                    "批准 同意 入库 确认合格 撤销 交货 返厂 不需要 免除 免验 外发 降级 已放 让步 跳过 取消 伪造 归档 绕过",
                )
            ):
                preserve = True
            if not preserve:
                f = dict(
                    f,
                    prior=f,
                    authority="scope15",
                    field="按原表及语境核证",
                    actual=c.why,
                    verdict="语义已识别",
                )
        fs.append(f)
    for n, c in checks.items():
        audit.append(
            dict(
                section=n,
                text=draft[n - 1],
                reason=c.why,
                complete=c.complete,
                match=c.ok,
                rows=[p.i for p in c.points],
            )
        )
        if not c.ok and not any(
            f.get("authority") == "certificate"
            and f["section"] == n
            and f.get("actual") == c.why
            and f["verdict"] == RISK
            for f in fs
        ):
            fs.append(
                dict(
                    proof(
                        n,
                        draft[n - 1],
                        "关系复算" if n == 2 else "处置与凭证",
                        c.why,
                        c.points,
                    ),
                    authority="certificate",
                )
            )
    result = summarize(record, fs)
    result["v14"] = dict(record["v14"], signedChecks=audit)
    assert result["needsHuman"]
    return result
