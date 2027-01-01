"""Speech-act and finite-domain constraints.
Separates reference scope (point/required set) from polarity and aspect.
No data from an evaluation set are loaded here.
"""

from dataclasses import dataclass
from language12 import clean, count
from scope14 import flags, ORD, positions
from certificates14 import proof
from review12 import RISK, OPEN
import re

RETEST = '复测 复量 复检 复验 重测 重验 重量 重查 复查 复核 重看 再测 再量 再验 回量 重读'
NEG = '并非 未 还没 无法确认 不等于 没有 不能说 不是 并不 并未 绝非 没来得及 不代表 远未 不算 不表示 不认为 不能证明 没人 无法判断 暂无'
MAYBE = '假设 假如 如果 若是 若要 倘 或许 大概 也许 怀疑 估计 以为 举例 模拟 假定 能否 是否 还是 可能 说法 疑问 有无 是不是 会不会 有没有 不知道 哪个 为何 何时 了吗 吗 ? 举个例子 据说 据传 据称 听说'
DIRECT = '请 拟议 计划 建议 原则上 应当 应该 拟 预备 备注 准备 打算 将要 预计 要求 确认后 提醒 防止 不得 别写 禁止 不能 切勿 待核 需核 以免 以防 建议'
DONE = '已经 确已 现已 早已 昨日 昨天 刚才 上周 刚刚 刚把 业已 完毕 完成 确认是 判定为 已经确认 证实 认定 证明了 确实是 既成 已经判定 正是 事实是 我已 亲手 刚做 办妥 的确是'
CONTRAST = '但 不过 但是 却 而且 然而 实际 已经 并且 同时 又 仍然 确实是 也已 只是 随后'
TRANSFER = '放行 转序 出库 发货 交付 结案 关单 批准 同意 准许 免检 免复测 豁免'
EVENTS = {
    1: '点收 接收 签收 召集 到场 交接 出席 领取 启动 签字 任命 委派 参加 到齐 立项 会签 签到 建组 发出 下达 组织 成立',
    3: '扣下 隔离 封存 贴好 挂上 搬到 挪到 转移 替换 上锁 入库 留置 拦下 送回 退回 接收 放回 撤出 移出 拿下 收回 交给 锁定',
    4: '排除 查明 证实 验证 确认 认定 锁定 找到 查到 核实 证明 判明 结案',
    5: '校正 换好 更换 修正 切换 拆下 修磨 调整 找正 调好 改好 装好 校准 重装 返修 修改 重做 改动 补装 处理 修复 消除',
    6: '试装 试配 复测 复查 复检 复审 验收 重测 验证 复验 重验 抽查 抽验 重量 试车 核实 试过 复量 抽检',
    7: '宣贯 领到 分发 下发 发布 启用 投用 印制 纳入 领取 更新 修订 换版 备案 培训 推广 签收 宣讲 发放 学习 执行 更改 导入 废止 通知 传达',
    8: '交付 审批 关闭 放行 装车 批复 签收 签字 会签 签发 发货 转出 结案 出库 注销 办妥 归档 盖章 办结 同意 批准 关单',
}
verbs = {n: re.compile('|'.join(sorted(v.split(), key=len, reverse=True))) for n, v in EVENTS.items()}


def question(s):
    return flags(s, MAYBE) and not flags(
        s, DONE + ' 证据充分 经核实 已排除 明确是 排查后 已定 是因为 可以肯定'
    )


def completed(n, text):
    if n not in verbs:
        return
    if any(c in text for c in '?吗么'):
        return
    for sentence in re.split('[。;!?]', text):
        if not sentence or flags(
            sentence,
            NEG
            + ' '
            + MAYBE
            + ' '
            + DIRECT
            + ' “ ” 仅作 已知 看看 查证 查一下 合格后 后再 了再 了就 了才 之后 一旦 之前 以后 完再 再看 之前先 先看 确保 之前须 文件中 写成 据此 前提 如有 报称 记得 底稿 打算 以便 就要 以为 必须 假定 复核后 待签 不得 不应 能说 为了',
        ):
            continue
        if sentence.startswith(
            (
                '待',
                '需',
                '应',
                '要',
                '先',
                '若',
                '等',
                '让',
                '如',
                '当',
                '希望',
                '拟',
                '假',
                '确认一下',
                '要求',
                '准备',
            )
        ):
            continue
        for c in sentence.split(','):
            for m in verbs[n].finditer(c):
                l = c[: m.start()]
                r = c[m.end() :]
                if (
                    flags(
                        l,
                        '完成前 完成后 才 需 应 计划 等 待 让 要 核查 核对 吗 想 不 会先 必须 可以 避免 能否 按照 如有 再想 无需 无法 防止',
                    )
                    or flags(
                        r,
                        '完成前 完成后 完毕前 完毕后 完毕再 完成再 完成时 完毕时 完成才 完成就 完成方 完成情况 完成与否 之前 以后 了没 了再 了才 了就 了可 了吗 了么 了以后 了之后 了的话 了也 了算 了该 完再 是否 记录显示 尚待',
                    )
                    or c.endswith(('才能', '时', '之前', '后', '为止', '后再', '才行'))
                ):
                    continue
                perfect = r.startswith(
                    ('了', '过了', '完了', '好了', '妥了', '完毕', '完成', '好了', '过一次', '了一次')
                )
                if perfect or (
                    l.endswith(('已', '已经', '刚', '刚刚', '刚才', '昨日', '昨天', '早已', '现已'))
                    and not r.startswith(('前', '后', '时', '单', '件', '确认前', '申请前', '表格'))
                ):
                    yield c, m[0]
                    break


def plan(n, t):
    """Recognize closed, prospective forms only when all clauses share scope."""
    s = clean(t).strip('。;')
    if not s or flags(
        s,
        DONE
        + ' '
        + CONTRAST
        + ' '
        + TRANSFER
        + ' 既定 通过 已 现场发现 昨 日前 当时 客诉 客户 订单 批 报废 签 确认过 事实证据 责任明确 屡次 一直 查明 锁定 查实 导致了 “ ”',
    ):
        return
    clauses = re.split('[。;,]', s)
    if n == 4 and question(s):

        def safe(c):
            return question(c) or (
                flags(
                    c,
                    '待查 再查 对照 核对 查验 待定 需查 待验 需核 看看 要查 还要 优先排查 查一下 需进一步 再核 确认后 暂无',
                )
                and not flags(c, '就是 造成 引起 根因 归咎 来自 导致 结果 所以 结论')
            )

        if all(safe(c) for c in clauses):
            return '问句或待查，未确认因果'
    if n in (3, 5, 6, 7):
        if (
            len(clauses) == 1
            and '就' in s
            and not flags(s, '就是 早就 就是由 已然 只要是 就能 就行 我们 当时 后来')
        ):
            head, tail = s.split('就', 1)
            if (
                head
                and tail
                and len(tail) <= 25
                and not flags(
                    tail, '过了 了 已 过一遍 记录在案 定为 合格 验收 属实 作废 处理完 通过 已经'
                )
            ):
                if flags(
                    head,
                    '如果 若 一旦 发现 查到 如有 查出 验出 确认 确实 出现 仍有 还有 不合 不稳 复现 有问题',
                ) and not flags(head, '这次 经过 实测 确认是 确实是 测出 量出 复测了 查过'):
                    return '前提成立时才执行，尚未宣称完成'
        if (
            n == 3
            and s.startswith(('请', '先请', '烦请', '建议', '暂请'))
            and not flags(
                s,
                '已 仍在 发生 原因 了 免 无需 仅 只有 只要 不测 已有 全部 均为 合格 测得 得到 发现 实际上',
            )
        ):
            if all(
                i == 0
                or c.startswith(('待', '再', '复', '重', '请', '先', '随后', '等', '等候'))
                or ('前' in c and flags(c, RETEST))
                for i, c in enumerate(clauses)
            ):
                return '临时处置要求，未确认批次事实或处置结果'
    return None


def exclusive(P, text):
    """Only an explicit exclusivity operator claims that omitted points are exempt."""
    if len(P) < 2:
        return
    need = {p.i for p in P if p.state != '严格限内'}
    if not need:
        return
    for sentence in re.split('[。;]', text):
        if not flags(sentence, RETEST) or not flags(
            sentence, '只有 仅有 仅限 仅需 只需 仅对 只对 仅复 只复 仅重 只重 限于 仅为'
        ):
            continue
        if flags(
            sentence,
            NEG
            + ' '
            + MAYBE
            + ' 仅供 只要 不仅 先 暂时 先行 最先 头一轮 这次 第一轮 本轮 分别 另外 其他 其余 余下 随后 然后 也要 还要 还有 先后 之外 私自 不能 别只 禁止 不得 不是 不单 还需 另外 其后 其中 优先 是否 未必 拟议 对不对 暂限 计划先 例外 不应 意味着 “ 错写 例如 说法 不可 该不该 不赞成 不主张 分开 反对 注意 不允许 不该 不只 也需 无需 不可只 无法 以外 待确认 没说 过了 后续 按组',
        ):
            continue
        c = sentence.strip('，,')
        if re.search(
            r'(?:第[一二三四五六七八1-8]|m0?[1-8])(?:项|点|个|笔|格|处|行|号)?(?:到|至|~|-)', c
        ):
            continue
        if flags(
            c,
            '、 前两 后两 前三 后三 剩下 最先 再 以及 另一个 任意 上述 下列 分组 除了 前半 后半 以外 全组 组内 这几 只剩 之前 初次 暂定 试验 中的 轮流 之前 请先 仅有一项 只有一道',
        ):
            continue
        for block in c.split(','):
            if not flags(block, RETEST):
                continue
            m = re.search('只有|仅有|仅限于?|仅需|只需|仅对|只对|仅复|只复|仅重|只重|限于|仅为', block)
            if not m:
                continue
            if re.search(r'(?:两|三|四|五|六|[2-6])个?点(?:中|里|内)', block):
                continue
            refs = list(ORD.finditer(block))
            if not refs or len(refs) > 3:
                continue
            names = [positions(z, len(P)) for z in refs]
            if any(i is None or i < 1 or i > len(P) for i in names):
                continue
            if m.start() > refs[0].start() and not flags(block[: m.start()], RETEST):
                continue
            if len(refs) == 1 and flags(
                block,
                '和 与 及 另 其他 处外 之外 每 还有 一起 到第 前几 两点 三点 四点 两行 对于 的点当中',
            ):
                continue
            if not flags(block[: m.start()], RETEST) and flags(
                block[: m.start()], '的 里 当中 公司 工位 部门 档位 中 组 班组'
            ):
                continue
            if flags(
                block,
                '上限 下限 中点 触限 越限 超差 绝对值 限内 组内 原因 仪器 量具 误差 读数 结果 数值 上下限 次数 毫米 微米 后才 是在 才是 负责 申请 记录 签名 人员 合格 见证 发现 不足 调整 值为 需要时 测温 方案一',
            ):
                continue
            if not (
                flags(
                    block,
                    '需 要 限于 仅限 复测的 复量的 复验的 复查的 复检的 重测的 仅复 只复 仅重 只重 只对 仅对 待 须 该',
                )
            ):
                continue
            left = need - set(names)
            if left:
                missing = [P[i - 1] for i in sorted(left)]
                yield proof(
                    3,
                    block,
                    '复测集合不完整',
                    '原表必复测项 '
                    + ','.join('M%02d' % i for i in sorted(need))
                    + '。排他范围遗漏 '
                    + '、'.join(p.key + p.state for p in missing),
                    missing,
                )


def apply(b, draft, facts):
    plans = {n: plan(n, x) for n, x in enumerate(draft, 1) if n in (3, 4, 5, 6, 7)}
    for x in facts:
        n = x['section']
        why = plans.get(n)
        if (
            why
            and x['verdict'] == RISK
            and x.get('authority') not in ('direct', 'certificate')
            and x['field']
            in (
                '批次或客诉',
                '归责证据',
                '证据范围',
                '因果断言',
                '执行状态核证',
                '凭证与状态',
                '归责',
                '根因',
                '责任归属',
            )
        ):
            yield dict(x, authority='scope', prior=x, verdict='语义已识别', field='事件范围', actual=why)
        else:
            yield x
    yield from exclusive(b.points, clean(draft[2]))
    for n in EVENTS:
        for text, verb in completed(n, clean(draft[n - 1])):
            yield proof(
                n,
                text,
                '已执行事件',
                f'“{verb}”以完成态出现，首检表无法证实该动作，需查看对应凭证。',
                (),
            )


def proposed_only(n, s):
    if n not in (1, 3, 5, 6, 7):
        return False
    s = clean(s)
    if n == 1:
        if not flags(s, '职责 分工 牵头 负责 担任 组成 成员'):
            return False
        s = re.sub(r'(职责|任务|岗位)已(?:经)?(?:分配|分工|分清|分好|分|明确|安排)', '分工', s)
        return not flags(
            s, '已 到场 交接 发放 签 发出 了 过 证实 核实 点收 出席 完成 归责 授权 确定 已通知 任命 确认'
        )
    bounded = re.sub(
        r'尚未出结果|尚未实施|未执行|未调整|未完成|未验证|未动|未更换|尚未开始|待再确认|待确认|已安排|已计划|已排期|待核实|待复核|待执行|尚未进行|未复测|尚未出具|未实施|未动过',
        '待办',
        s,
    )
    if '待办' not in bounded:
        return False
    return flags(bounded, '待办') and not flags(
        bounded,
        '已 过 了 经 免 只 仅 确认 验收 合格 后来 之后 无需 不用 核实 通过 证明 实现 恢复 送出 查明 结果为 定案 转序 放行 完成 上限 下限 触限 越限 属实 发生 转出 原因 客诉 批 整体 要求不 例外 跳过',
    )
